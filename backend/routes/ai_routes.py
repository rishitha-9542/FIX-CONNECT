"""
FIXCONNECT - AI Diagnostic API Routes
Provides endpoints for local AI problem diagnosis, diagnostic history,
customer accuracy feedback, and taxonomy retrieval.
Zero external AI APIs.
"""

from flask import Blueprint, request
from backend.extensions import db
from backend.middleware.auth_middleware import get_current_user
from backend.models import AiPrediction
from backend.services.ai_service import AiService
from backend.services.i18n_service import I18nService
from backend.utils.response import ApiResponse

ai_bp = Blueprint('ai', __name__, url_prefix='/api/ai')


@ai_bp.route('/diagnose', methods=['POST'])
def diagnose_problem():
    """
    Diagnoses customer appliance symptoms using local AI.
    Payload: { "description": str, "device_category": Optional[str], "language": Optional[str] }
    """
    data = request.get_json() or {}
    description = data.get('description', '').strip()
    device_hint = data.get('device_category') or data.get('device')
    current_user = get_current_user()
    user_id = current_user.id if current_user else None

    # Detect user language from request, session, or default
    req_lang = data.get('language')
    if not req_lang:
        req_lang = I18nService.get_user_language_preference(user_id)

    if not description:
        return ApiResponse.bad_request("Please provide a description of the appliance problem.")

    result = AiService.diagnose_problem(
        text=description,
        user_id=user_id,
        user_lang=req_lang,
        device_hint=device_hint
    )

    return ApiResponse.success(result, "Diagnosis completed successfully.")


@ai_bp.route('/history', methods=['GET'])
def get_diagnosis_history():
    """Returns AI diagnostic history for the logged-in customer."""
    current_user = get_current_user()
    if not current_user:
        return ApiResponse.unauthorized("Authentication required to view diagnostic history.")

    history = AiService.get_customer_history(user_id=current_user.id)
    return ApiResponse.success(history, "Customer diagnostic history retrieved.")


@ai_bp.route('/history/<int:prediction_id>/action', methods=['POST'])
def update_history_action(prediction_id):
    """
    Records customer outcome following an AI diagnosis.
    Payload: { "action": "DIY_SOLVED" | "BOOKING_INITIATED" | "DISCARDED", "booking_id": Optional[int] }
    """
    current_user = get_current_user()
    pred = db.session.get(AiPrediction, prediction_id)
    if pred and pred.user_id is not None:
        if not current_user:
            return ApiResponse.unauthorized("Authentication required to update this diagnosis.")
        if current_user.role != 'ADMIN' and pred.user_id != current_user.id:
            return ApiResponse.forbidden("You are not authorized to update another user's diagnosis.")

    data = request.get_json() or {}
    action = data.get('action', 'VIEWED')
    booking_id = data.get('booking_id')
    user_id = current_user.id if current_user else None

    success = AiService.update_history_action(
        prediction_id=prediction_id,
        user_id=user_id,
        action=action,
        booking_id=booking_id
    )

    if success:
        return ApiResponse.success({"prediction_id": prediction_id, "action": action}, "Action recorded.")
    return ApiResponse.bad_request("Could not record diagnostic outcome.")


@ai_bp.route('/feedback', methods=['POST'])
def record_feedback():
    """
    Records customer feedback on AI diagnostic accuracy.
    Payload: { "prediction_id": int, "is_accurate": bool, "user_correction": Optional[str], "feedback_text": Optional[str] }
    """
    data = request.get_json() or {}
    prediction_id = data.get('prediction_id')
    is_accurate = data.get('is_accurate', True)
    user_correction = data.get('user_correction')
    feedback_text = data.get('feedback_text')
    current_user = get_current_user()
    user_id = current_user.id if current_user else None

    if not prediction_id:
        return ApiResponse.bad_request("Prediction ID is required for feedback.")

    pred = db.session.get(AiPrediction, prediction_id)
    if pred and pred.user_id is not None:
        if not current_user:
            return ApiResponse.unauthorized("Authentication required to submit feedback on this diagnosis.")
        if current_user.role != 'ADMIN' and pred.user_id != current_user.id:
            return ApiResponse.forbidden("You are not authorized to submit feedback for another user's diagnosis.")

    success = AiService.record_feedback(
        prediction_id=prediction_id,
        user_id=user_id,
        is_accurate=bool(is_accurate),
        user_correction=user_correction,
        feedback_text=feedback_text
    )

    if success:
        return ApiResponse.success(None, "Thank you for your feedback.")
    return ApiResponse.bad_request("Could not save diagnostic feedback.")


@ai_bp.route('/taxonomy', methods=['GET'])
def get_taxonomy():
    """Returns supported appliance categories and diagnostic problem taxonomy."""
    from ai_ml.data.categories import DEVICE_CATEGORIES, PROBLEM_TAXONOMY, DEVICE_METADATA
    return ApiResponse.success({
        'categories': DEVICE_CATEGORIES,
        'metadata': DEVICE_METADATA,
        'taxonomy': PROBLEM_TAXONOMY
    }, "Appliance diagnostic taxonomy retrieved.")
