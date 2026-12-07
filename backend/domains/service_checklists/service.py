"""
FIXCONNECT - Service Checklists Business Service
"""

import uuid

from backend.domains.service_checklists.checklist_engine import evaluate_execution_gate
from backend.domains.service_checklists.models import (
    BookingChecklistExecution,
    ChecklistStepObservation,
    SopChecklistTemplate,
    SopTemplateStep,
)
from backend.domains.service_checklists.validators import ChecklistDomainError, validate_template_payload
from backend.extensions import db


class ServiceChecklistService:

    @staticmethod
    def get_overview() -> dict:
        templates = SopChecklistTemplate.query.order_by(SopChecklistTemplate.id.desc()).limit(50).all()
        executions = BookingChecklistExecution.query.order_by(BookingChecklistExecution.id.desc()).limit(50).all()
        return {
            'kpis': {
                'active_templates': sum(1 for t in templates if t.is_active),
                'total_executions': len(executions),
                'signed_off_jobs': sum(1 for e in executions if e.status == 'SIGNED_OFF'),
                'safety_failures': sum(1 for e in executions if e.status == 'FAILED_SAFETY'),
            },
            'templates': [t.to_dict() for t in templates],
            'executions': [e.to_dict() for e in executions],
        }

    @staticmethod
    def create_template(payload: dict) -> dict:
        data = validate_template_payload(payload)
        code = data['template_code'] or f"SOP-{data['device_category'][:4]}-{uuid.uuid4().hex[:5].upper()}"
        if SopChecklistTemplate.query.filter_by(template_code=code).first():
            raise ChecklistDomainError(f"Template '{code}' already exists", 409)
        tmpl = SopChecklistTemplate(
            template_code=code,
            device_category=data['device_category'],
            service_type=data['service_type'],
            title=data['title'],
            estimated_minutes=data['estimated_minutes'],
            is_active=True,
        )
        db.session.add(tmpl)
        db.session.flush()

        steps_out = []
        for idx, step in enumerate(data['steps'], start=1):
            st = SopTemplateStep(
                template_id=tmpl.id,
                step_order=int(step.get('step_order', idx)),
                step_title=str(step.get('step_title', f'Step {idx}'))[:140],
                is_critical_safety=bool(step.get('is_critical_safety', False)),
                expected_reading_unit=step.get('expected_reading_unit'),
            )
            db.session.add(st)
            db.session.flush()
            steps_out.append(st.to_dict())

        db.session.commit()
        return {'template': tmpl.to_dict(), 'steps': steps_out}

    @staticmethod
    def start_execution(booking_id: int, technician_id: int, template_id: int, pin: str = '4821') -> dict:
        if booking_id <= 0 or technician_id <= 0:
            raise ChecklistDomainError("booking_id and technician_id must be positive", 400)
        tmpl = db.session.get(SopChecklistTemplate, template_id)
        if not tmpl or not tmpl.is_active:
            raise ChecklistDomainError("Checklist template unavailable", 404)
        total_steps = SopTemplateStep.query.filter_by(template_id=tmpl.id).count()
        exe = BookingChecklistExecution(
            execution_ref=f"CHK-{uuid.uuid4().hex[:10].upper()}",
            booking_id=booking_id,
            technician_id=technician_id,
            template_id=tmpl.id,
            completed_steps=0,
            total_steps=total_steps,
            safety_passed=True,
            customer_signoff_pin=str(pin)[:12],
            status='IN_PROGRESS',
        )
        db.session.add(exe)
        db.session.commit()
        return exe.to_dict()

    @staticmethod
    def record_step(execution_id: int, step_id: int, passed: bool, measured_value: str | None = None, remarks: str | None = None) -> dict:
        exe = db.session.get(BookingChecklistExecution, execution_id)
        if not exe:
            raise ChecklistDomainError("Execution not found", 404)
        step = db.session.get(SopTemplateStep, step_id)
        if not step or step.template_id != exe.template_id:
            raise ChecklistDomainError("Step does not belong to execution template", 404)

        obs = ChecklistStepObservation(
            execution_id=exe.id,
            step_id=step.id,
            measured_value=str(measured_value)[:64] if measured_value is not None else None,
            passed=bool(passed),
            remarks=str(remarks)[:200] if remarks is not None else None,
        )
        db.session.add(obs)
        db.session.flush()

        all_obs = ChecklistStepObservation.query.filter_by(execution_id=exe.id).all()
        critical_ids = {
            s.id for s in SopTemplateStep.query.filter_by(template_id=exe.template_id, is_critical_safety=True).all()
        }
        gate = evaluate_execution_gate(
            total_steps=exe.total_steps,
            observations=[{'step_id': o.step_id, 'passed': o.passed} for o in all_obs],
            critical_step_ids=critical_ids,
        )
        exe.completed_steps = gate['completed_steps']
        exe.safety_passed = gate['safety_passed']
        exe.status = gate['status']
        db.session.commit()
        return {'observation': obs.to_dict(), 'execution': exe.to_dict()}

    @staticmethod
    def customer_signoff(execution_id: int, pin: str) -> dict:
        exe = db.session.get(BookingChecklistExecution, execution_id)
        if not exe:
            raise ChecklistDomainError("Execution not found", 404)
        if not exe.safety_passed or exe.status != 'AWAITING_SIGNOFF':
            raise ChecklistDomainError(f"Execution status '{exe.status}' cannot be signed off", 422)
        if str(pin).strip() != str(exe.customer_signoff_pin or '').strip():
            raise ChecklistDomainError("Invalid customer handover PIN", 403)
        exe.status = 'SIGNED_OFF'
        db.session.commit()
        return exe.to_dict()
