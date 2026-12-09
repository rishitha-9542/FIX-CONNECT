"""
FIXCONNECT - Routes Package
Registers all modular REST blueprints onto the Flask application.
"""

from backend.routes.auth_routes import auth_bp
from backend.routes.customer_routes import customer_bp
from backend.routes.technician_routes import technician_bp
from backend.routes.admin_routes import admin_bp
from backend.routes.booking_routes import booking_bp
from backend.routes.technician_search_routes import technician_search_bp
from backend.routes.location_routes import location_bp
from backend.routes.inspection_routes import inspection_bp
from backend.routes.estimate_routes import estimate_bp
from backend.routes.payment_routes import payment_bp
from backend.routes.review_routes import review_bp
from backend.routes.complaint_routes import complaint_bp
from backend.routes.notification_routes import notification_bp
from backend.routes.reliability_routes import reliability_bp
from backend.routes.ai_routes import ai_bp
from backend.routes.i18n_routes import i18n_bp
from backend.routes.audit_routes import audit_bp
from backend.routes.dispute_routes import dispute_bp
from backend.routes.inventory_routes import inventory_bp
from backend.routes.scheduler_routes import scheduler_bp
from backend.routes.analytics_routes import analytics_bp
from backend.routes.warranty_routes import warranty_bp
from backend.routes.advanced_diagnostics_routes import advanced_diagnostics_bp
from backend.routes.pricing_routes import pricing_bp
from backend.routes.tax_withholding_routes import tax_withholding_bp
from backend.domains.support_desk.routes import support_desk_bp
from backend.domains.branch_ops.routes import branch_ops_bp
from backend.domains.amc_contracts.routes import amc_contracts_bp
from backend.domains.b2b_facilities.routes import b2b_facilities_bp
from backend.domains.quality_ops.routes import quality_ops_bp
from backend.domains.appliance_passport.routes import appliance_passport_bp
from backend.domains.finance_reconciliation.routes import finance_recon_bp
from backend.domains.insurance_rma.routes import insurance_rma_bp
from backend.domains.academy_ops.routes import academy_ops_bp
from backend.domains.integrations_hub.routes import integrations_hub_bp
from backend.domains.parts_serialization.routes import parts_serial_bp
from backend.domains.procurement_rfq.routes import procurement_rfq_bp
from backend.domains.grn_warehouse.routes import grn_warehouse_bp
from backend.domains.supplier_scorecards.routes import supplier_scorecards_bp
from backend.domains.demand_forecasting.routes import demand_forecasting_bp
from backend.domains.workforce_rostering.routes import workforce_rostering_bp
from backend.domains.incentives_payroll.routes import incentives_payroll_bp
from backend.domains.customer_loyalty.routes import customer_loyalty_bp
from backend.domains.referral_campaigns.routes import referral_campaigns_bp
from backend.domains.customer_prefs.routes import customer_prefs_bp
from backend.domains.comms_templates.routes import comms_templates_bp
from backend.domains.sla_automation.routes import sla_automation_bp
from backend.domains.workflow_rules.routes import workflow_rules_bp
from backend.domains.scheduled_exports.routes import scheduled_exports_bp
from backend.domains.bi_cohorts.routes import bi_cohorts_bp
from backend.domains.customer_feedback.routes import customer_feedback_bp
from backend.domains.field_telemetry.routes import field_telemetry_bp
from backend.domains.quote_negotiation.routes import quote_negotiation_bp
from backend.domains.rbac_governance.routes import rbac_governance_bp
from backend.domains.warranty_claims_hub.routes import warranty_claims_hub_bp
from backend.domains.asset_lifecycle.routes import asset_lifecycle_bp
from backend.domains.route_optimization.routes import route_optimization_bp
from backend.domains.gst_compliance.routes import gst_compliance_bp
from backend.domains.parts_warranty_vault.routes import parts_warranty_vault_bp
from backend.domains.disaster_recovery.routes import disaster_recovery_bp
from backend.domains.escrow_settlements.routes import escrow_settlements_bp
from backend.domains.skill_certification.routes import skill_certification_bp
from backend.domains.customer_subscriptions.routes import customer_subscriptions_bp
from backend.domains.dynamic_pricing_rules.routes import dynamic_pricing_rules_bp
from backend.domains.vendor_portal_sync.routes import vendor_portal_sync_bp
from backend.domains.fraud_telemetry.routes import fraud_telemetry_bp
from backend.domains.partner_onboarding.routes import partner_onboarding_bp
from backend.domains.service_checklists.routes import service_checklists_bp
from backend.domains.cash_collection.routes import cash_collection_bp
from backend.domains.customer_chat_ops.routes import customer_chat_ops_bp
from backend.domains.fleet_maintenance.routes import fleet_maintenance_bp
from backend.domains.holiday_capacity.routes import holiday_capacity_bp
from backend.domains.spare_returns.routes import spare_returns_bp
from backend.domains.escalation_desk.routes import escalation_desk_bp
from backend.domains.audit_compliance.routes import audit_compliance_bp
from backend.domains.diagnostic_knowledge.routes import diagnostic_knowledge_bp
from backend.domains.technician_rewards.routes import technician_rewards_bp
from backend.domains.b2c_invoices.routes import b2c_invoices_bp
from backend.domains.zone_expansion.routes import zone_expansion_bp
from backend.domains.alert_routing.routes import alert_routing_bp
from backend.domains.device_reconditioning.routes import device_reconditioning_bp
from backend.domains.appointment_reminders.routes import appointment_reminders_bp
from backend.domains.settlement_disputes.routes import settlement_disputes_bp
from backend.domains.service_catalog_v2.routes import service_catalog_v2_bp
from backend.domains.amc_renewal_automation.routes import amc_renewal_automation_bp
from backend.domains.warehouse_transfers.routes import warehouse_transfers_bp
from backend.domains.technician_safety_gear.routes import technician_safety_gear_bp
from backend.domains.customer_referral_tiers.routes import customer_referral_tiers_bp
from backend.domains.api_webhook_dispatch.routes import api_webhook_dispatch_bp
from backend.domains.appliance_recall_notices.routes import appliance_recall_notices_bp
from backend.domains.b2b_contract_slas.routes import b2b_contract_slas_bp
from backend.domains.support_call_qa.routes import support_call_qa_bp
from backend.domains.spare_demand_spikes.routes import spare_demand_spikes_bp
from backend.domains.technician_mentorship.routes import technician_mentorship_bp
from backend.domains.digital_warranty_cards.routes import digital_warranty_cards_bp
from backend.domains.slot_surge_throttling.routes import slot_surge_throttling_bp
from backend.domains.gst_tds_challans.routes import gst_tds_challans_bp
from backend.domains.customer_health_index.routes import customer_health_index_bp
from backend.domains.knowledge_base_cms.routes import knowledge_base_cms_bp
from backend.domains.eco_disposal_recycling.routes import eco_disposal_recycling_bp
from backend.domains.promo_budget_controls.routes import promo_budget_controls_bp
from backend.domains.dispatch_sla_heatmap.routes import dispatch_sla_heatmap_bp
from backend.domains.live_video_triage.routes import live_video_triage_bp

ALL_BLUEPRINTS = [
    auth_bp,
    customer_bp,
    technician_bp,
    admin_bp,
    booking_bp,
    technician_search_bp,
    location_bp,
    inspection_bp,
    estimate_bp,
    payment_bp,
    review_bp,
    complaint_bp,
    notification_bp,
    reliability_bp,
    ai_bp,
    i18n_bp,
    audit_bp,
    dispute_bp,
    inventory_bp,
    scheduler_bp,
    analytics_bp,
    warranty_bp,
    advanced_diagnostics_bp,
    pricing_bp,
    tax_withholding_bp,
    support_desk_bp,
    branch_ops_bp,
    amc_contracts_bp,
    b2b_facilities_bp,
    quality_ops_bp,
    appliance_passport_bp,
    finance_recon_bp,
    insurance_rma_bp,
    academy_ops_bp,
    integrations_hub_bp,
    parts_serial_bp,
    procurement_rfq_bp,
    grn_warehouse_bp,
    supplier_scorecards_bp,
    demand_forecasting_bp,
    workforce_rostering_bp,
    incentives_payroll_bp,
    customer_loyalty_bp,
    referral_campaigns_bp,
    customer_prefs_bp,
    comms_templates_bp,
    sla_automation_bp,
    workflow_rules_bp,
    scheduled_exports_bp,
    bi_cohorts_bp,
    customer_feedback_bp,
    field_telemetry_bp,
    quote_negotiation_bp,
    rbac_governance_bp,
    warranty_claims_hub_bp,
    asset_lifecycle_bp,
    route_optimization_bp,
    gst_compliance_bp,
    parts_warranty_vault_bp,
    disaster_recovery_bp,
    escrow_settlements_bp,
    skill_certification_bp,
    customer_subscriptions_bp,
    dynamic_pricing_rules_bp,
    vendor_portal_sync_bp,
    fraud_telemetry_bp,
    partner_onboarding_bp,
    service_checklists_bp,
    cash_collection_bp,
    customer_chat_ops_bp,
    fleet_maintenance_bp,
    holiday_capacity_bp,
    spare_returns_bp,
    escalation_desk_bp,
    audit_compliance_bp,
    diagnostic_knowledge_bp,
    technician_rewards_bp,
    b2c_invoices_bp,
    zone_expansion_bp,
    alert_routing_bp,
    device_reconditioning_bp,
    appointment_reminders_bp,
    settlement_disputes_bp,
    service_catalog_v2_bp,
    amc_renewal_automation_bp,
    warehouse_transfers_bp,
    technician_safety_gear_bp,
    customer_referral_tiers_bp,
    api_webhook_dispatch_bp,
    appliance_recall_notices_bp,
    b2b_contract_slas_bp,
    support_call_qa_bp,
    spare_demand_spikes_bp,
    technician_mentorship_bp,
    digital_warranty_cards_bp,
    slot_surge_throttling_bp,
    gst_tds_challans_bp,
    customer_health_index_bp,
    knowledge_base_cms_bp,
    eco_disposal_recycling_bp,
    promo_budget_controls_bp,
    dispatch_sla_heatmap_bp,
    live_video_triage_bp
]


def register_routes(app):
    """Registers all REST API blueprints."""
    for bp in ALL_BLUEPRINTS:
        app.register_blueprint(bp)
