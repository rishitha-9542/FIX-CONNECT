"""
FIXCONNECT - Models Package
Exports all SQLAlchemy models for easy importing.
"""

from backend.models.user import User, Customer, Technician, Admin, TechnicianVerification
from backend.models.auth_security import PasswordResetToken, RevokedToken
from backend.models.device import Skill, DeviceCategory, Device, ProblemCategory, Problem, Solution, technician_skills
from backend.models.location import ServiceArea
from backend.models.booking import Booking, BookingStatusHistory
from backend.models.inspection import Inspection
from backend.models.estimate import Estimate, EstimateItem
from backend.models.payment import Payment
from backend.models.review import Review
from backend.models.complaint import Complaint, ComplaintUpdate
from backend.models.complaint_sla import ComplaintEscalationLog, ComplaintCompensationVoucher
from backend.models.notification import Notification
from backend.models.reliability import Reliability, RepairRecord
from backend.models.ops_monitoring import SLAMonitorIncident, FraudWatchdogIncident
from backend.models.dispute import Dispute, DisputeEvidence, DisputeMessage
from backend.models.warranty import WarrantyClaim, WarrantyCertificate, WarrantyClaimEvent
from backend.models.activity_log import ActivityLog
from backend.models.comms import NotificationPreference, CommunicationDispatchLog
from backend.models.escrow import EscrowVault, EscrowLedgerEntry
from backend.models.inventory_operations import (
    PurchaseOrder,
    WarehouseTransferManifest,
    SparePartRecord,
    PartReservationRecord,
    InventoryAdjustmentLog,
)
from backend.models.scheduling import SlotReservation
from backend.models.tax_withholding import ContractorTaxProfileRecord, TDSWithholdingRecord
from backend.models.technician_dispatch import TechnicianShiftLog, DispatchAssignmentLog
from backend.domains.support_desk.models import (
    SupportTicket,
    SupportTicketComment,
    SupportCannedResponse,
    SupportTicketAuditEvent,
)
from backend.domains.branch_ops.models import (
    ServiceBranch,
    BranchStaffAssignment,
    BranchCapacityWindow,
    BranchRoyaltySettlement,
    BranchEscalationTransfer,
)
from backend.domains.amc_contracts.models import (
    AMCPlan,
    AMCSubscription,
    AMCVisitSchedule,
    AMCRenewalEvent,
)
from backend.domains.b2b_facilities.models import (
    B2BAccount,
    FacilitySite,
    FacilityAsset,
    CommercialWorkOrder,
    B2BConsolidatedInvoice,
)
from backend.domains.quality_ops.models import (
    QAAuditTemplate,
    QAInspectionRun,
    CAPAReworkOrder,
    TechnicianQualityHold,
)
from backend.domains.appliance_passport.models import (
    CustomerAppliance,
    ApplianceServiceEvent,
    ApplianceOwnershipTransfer,
    EWasteTradeInQuote,
)
from backend.domains.finance_reconciliation.models import (
    CreditDebitNote,
    RefundDisbursementBatch,
    GatewayChargebackCase,
    BankStatementMatch,
)
from backend.domains.insurance_rma.models import (
    ProtectionPolicy,
    InsuranceClaim,
    RMAReturnOrder,
    VendorRMACreditNote,
)
from backend.domains.academy_ops.models import (
    AcademyCourse,
    TechnicianEnrollment,
    PracticalSignoff,
    ToolkitAsset,
    ToolkitCalibrationLog,
)
from backend.domains.integrations_hub.models import (
    PartnerIntegrationClient,
    WebhookEndpoint,
    WebhookDeliveryLog,
    ERPSyncJob,
)
from backend.domains.parts_serialization.models import (
    SerializedPartUnit,
    VanTrunkAllocation,
    PartCustodyEvent,
    QuarantineDefectHold,
)
from backend.domains.procurement_rfq.models import (
    RFQRequisition,
    VendorRFQBid,
    ProcurementBidAward,
    SupplierRateContract,
)
from backend.domains.grn_warehouse.models import (
    WarehouseBinSlot,
    GoodsReceiptNote,
    DockQCInspection,
    ReceiptVarianceClaim,
)
from backend.domains.supplier_scorecards.models import (
    SupplierProfile,
    SupplierDeliveryMetric,
    SupplierCAPAAction,
)
from backend.domains.demand_forecasting.models import (
    SpareDemandProfile,
    DemandForecastRun,
    AutoReplenishmentProposal,
)
from backend.domains.workforce_rostering.models import (
    TechnicianShiftAssignment,
    LeaveCompOffRequest,
    ShiftSwapRequest,
)
from backend.domains.incentives_payroll.models import (
    IncentiveRuleTier,
    TechnicianAdjustmentEntry,
    MonthlyPayoutSlip,
)
from backend.domains.customer_loyalty.models import (
    LoyaltyWallet,
    CoinLedgerTransaction,
    ReferralAttribution,
    RewardVoucher,
)
from backend.domains.referral_campaigns.models import (
    PromoCampaign,
    CampaignCouponCode,
    PromoRedemptionLog,
)
from backend.domains.customer_prefs.models import (
    CustomerSavedAddress,
    HouseholdDelegate,
    BookingPreferenceTemplate,
)
from backend.domains.comms_templates.models import (
    CommsTemplate,
    CommsTemplateVariant,
    CommsRenderAuditLog,
)
from backend.domains.sla_automation.models import (
    SlaPolicyRule,
    SlaEscalationEvent,
    SlaBreachWaiver,
)
from backend.domains.workflow_rules.models import (
    WorkflowRuleDefinition,
    WorkflowExecutionRun,
)
from backend.domains.scheduled_exports.models import (
    SavedReportFilter,
    ScheduledBriefingJob,
    AsyncExportArtifact,
)
from backend.domains.bi_cohorts.models import (
    CustomerCohortSnapshot,
    CategoryMarginWaterfall,
    TechnicianUnitEconomics,
)
from backend.domains.customer_feedback.models import (
    CsatSurveyTemplate,
    PostRepairSurveyResponse,
    ReviewModerationTicket,
    DetractorRecoveryAction,
)
from backend.domains.field_telemetry.models import (
    TelemetryGeofenceZone,
    TechnicianCheckinPing,
    EtaDriftForecast,
    OnSiteSafetyChecklist,
)
from backend.domains.quote_negotiation.models import (
    QuotePackageBundle,
    QuoteOptionTier,
    QuoteCounterOffer,
    QuoteLockRevision,
)
from backend.domains.rbac_governance.models import (
    RolePermissionMatrix,
    UserScopedGrant,
    MakerCheckerRequest,
    SensitiveAccessAudit,
)
from backend.domains.warranty_claims_hub.models import (
    WarrantyReservePool,
    RepeatDefectCluster,
    FreeRevisitDispatch,
    TechnicianReworkChargeback,
)
from backend.domains.asset_lifecycle.models import (
    HouseholdApplianceAsset,
    ApplianceErrorTelemetry,
    PredictivePmSchedule,
    RepairReplaceEvaluation,
)
from backend.domains.route_optimization.models import (
    DispatchWavePlan,
    TechnicianRouteStop,
    EmergencySlotInsertion,
    MileageFuelClaim,
)
from backend.domains.gst_compliance.models import (
    GstHsnSacCatalog,
    GstTaxInvoiceLedger,
    Gstr1FilingBatch,
    GstItcCreditAdjustment,
)
from backend.domains.parts_warranty_vault.models import (
    OemPartAuthenticitySeal,
    ManufacturerRecallCampaign,
    RefrigerantCylTracking,
    PartRecallClaim,
)
from backend.domains.disaster_recovery.models import (
    ServiceSloDefinition,
    CircuitBreakerState,
    DbBackupVerificationRun,
    SreIncidentRunbook,
)
from backend.domains.escrow_settlements.models import (
    SplitPayoutInstruction,
    SettlementBatchRun,
    TechnicianHoldbackReserve,
    PayoutRetryQueueItem,
)
from backend.domains.skill_certification.models import (
    CertificationTrack,
    TechnicianSkillLicense,
    MentorRideAlongAssessment,
    DispatchEligibilityCheckLog,
)
from backend.domains.customer_subscriptions.models import (
    MembershipPlan,
    CustomerSubscription,
    SubscriptionBenefitRedemption,
    SubscriptionDunningAttempt,
)
from backend.domains.dynamic_pricing_rules.models import (
    DynamicPricingRule,
    PricingRebateVoucher,
    PricingQuoteSimulation,
    PricingSurgeOverride,
)
from backend.domains.vendor_portal_sync.models import (
    VendorCatalogItem,
    VendorStockReservation,
    PartSubstitutionRule,
    ThreeWayMatchAudit,
)
from backend.domains.fraud_telemetry.models import (
    VelocityThresholdRule,
    FraudAnomalySignal,
    DeviceFingerprintLedger,
    FraudPayoutHold,
)
from backend.domains.partner_onboarding.models import (
    PartnerApplication,
    PartnerKycDocument,
    PartnerBackgroundCheck,
    StarterKitAssignment,
)
from backend.domains.service_checklists.models import (
    SopChecklistTemplate,
    SopTemplateStep,
    BookingChecklistExecution,
    ChecklistStepObservation,
)
from backend.domains.cash_collection.models import (
    TechnicianFloatLimit,
    CodCollectionEntry,
    CodDepositBatch,
    CodShortfallAdjustment,
)
from backend.domains.customer_chat_ops.models import (
    CannedQuickReply,
    BookingChatThread,
    ThreadMessage,
    ChatSlaEscalation,
)
from backend.domains.fleet_maintenance.models import (
    TechnicianVehicle,
    VehicleServiceLog,
    EvChargeSession,
    VehicleComplianceAlert,
)
from backend.domains.holiday_capacity.models import (
    HolidayCalendarEvent,
    StandbyRosterSlot,
    ZoneCapacityQuota,
    HolidayCapacityReservation,
)
from backend.domains.spare_returns.models import (
    SpareReturnAuthorization,
    ReturnHubInspection,
    TechnicianCreditMemo,
    DefectiveVendorClaim,
)
from backend.domains.escalation_desk.models import (
    GrievanceTicket,
    GoodwillCompensation,
    GrievanceRootCause,
    RegulatoryNoticeTracker,
)
from backend.domains.audit_compliance.models import (
    DataRetentionPolicy,
    UserConsentReceipt,
    DataSubjectRequest,
    RetentionPurgeLog,
)
from backend.domains.diagnostic_knowledge.models import (
    ApplianceSymptom,
    FaultDiagnosisNode,
    DiagnosticOutcomeLog,
    DiagnosticRepairTip,
)
from backend.domains.technician_rewards.models import (
    RewardMilestoneTier,
    TechnicianBadgeAward,
    MilestoneBonusPayout,
    TechnicianStreakRecord,
)
from backend.domains.b2c_invoices.models import (
    CustomerTaxInvoice,
    InvoiceLineItem,
    InvoiceCreditNote,
    InvoiceDeliveryLog,
)
from backend.domains.zone_expansion.models import (
    PincodeFeasibilityLead,
    WaitlistDemandSignal,
    ZoneLaunchBudget,
    ZoneGoLiveGate,
)
from backend.domains.alert_routing.models import (
    AlertRoutingPolicy,
    OnCallShiftRoster,
    OperationalIncident,
    IncidentPageDelivery,
)
from backend.domains.device_reconditioning.models import (
    RefurbishIntakeUnit,
    RefurbishWorkOrder,
    RefurbishQcCertificate,
    RefurbishResaleListing,
)
from backend.domains.appointment_reminders.models import (
    ReminderCadenceRule,
    ScheduledReminderJob,
    ReminderConfirmationLog,
    CustomerReminderPreference,
)
from backend.domains.settlement_disputes.models import (
    PayoutDisputeTicket,
    DisputeEvidenceAttachment,
    SettlementAdjustmentEntry,
    DisputeAuditLog,
)
from backend.domains.service_catalog_v2.models import (
    CatalogServicePackage,
    SeasonalServiceBundle,
    BundlePackageItem,
    CatalogBundleOrder,
)
from backend.domains.amc_renewal_automation.models import (
    AmcRenewalRule,
    AmcExpirationCandidate,
    AmcRenewalQuote,
    AmcRenewalConversionLog,
)
from backend.domains.warehouse_transfers.models import (
    HubStockBalance,
    InterHubTransferOrder,
    GatepassDispatchManifest,
    TransferReceivingAudit,
)
from backend.domains.technician_safety_gear.models import (
    TechnicianPpeKit,
    PpeSafetyInspection,
    ToolCalibrationLog,
    SafetyDispatchLockout,
)
from backend.domains.customer_referral_tiers.models import (
    AmbassadorTierConfig,
    CustomerReferralCode,
    ReferralAttributionEvent,
    ReferralRewardCredit,
)
from backend.domains.api_webhook_dispatch.models import (
    WebhookSubscriptionEndpoint,
    WebhookDeliveryJob,
    WebhookAttemptTrace,
    WebhookReplayAudit,
)
from backend.domains.appliance_recall_notices.models import (
    OemRecallBulletin,
    RecalledCustomerAsset,
    RecallSafetyDispatch,
    OemRecallClaim,
)
from backend.domains.b2b_contract_slas.models import (
    B2bSlaContractPolicy,
    B2bMonthlySlaScorecard,
    B2bSlaCreditNote,
    B2bSlaBreachTicket,
)
from backend.domains.support_call_qa.models import (
    SupportQaRubric,
    SupportCallAudit,
    AgentCoachingAction,
    QaCalibrationSession,
)
from backend.domains.spare_demand_spikes.models import (
    RegionalWeatherSignal,
    SpareBufferOverride,
    EmergencyReplenishTrigger,
    SpikeStockoutSaveLog,
)
from backend.domains.technician_mentorship.models import (
    MentorApprenticePairing,
    MentorshipShadowSession,
    ApprenticeReadinessScore,
    MentorStipendLedger,
)
from backend.domains.digital_warranty_cards.models import (
    DigitalWarrantyPasscard,
    WarrantyTransferRecord,
    WarrantyPreClaimCheck,
    WarrantyCoveragePerk,
)
from backend.domains.slot_surge_throttling.models import (
    SlotCapacityGate,
    OverflowWaitlistEntry,
    RescheduleIncentiveVoucher,
    HubLoadShedEvent,
)
from backend.domains.gst_tds_challans.models import (
    TdsChallanBatch,
    TdsTechnicianAllocation,
    Form16ACertificate,
    GstCreditReconcileLog,
)
from backend.domains.customer_health_index.models import (
    CustomerHealthSnapshot,
    ChurnSignalEvent,
    ProactiveRetentionOffer,
    RetentionOutcomeLog,
)
from backend.domains.knowledge_base_cms.models import (
    KbSafetyArticle,
    ApplianceErrorCodeIndex,
    KbArticleFeedbackVote,
    KbTranslationVariant,
)
from backend.domains.eco_disposal_recycling.models import (
    EwastePickupRequest,
    AuthorizedRecyclerManifest,
    GreenCreditReward,
    EcoComplianceCertificate,
)
from backend.domains.promo_budget_controls.models import (
    PromoCampaignCap,
    PromoBurnLedger,
    CircuitBreakerTrip,
    CouponLockRule,
)
from backend.domains.dispatch_sla_heatmap.models import (
    MicroZoneSlaBucket,
    DispatchLatencySample,
    MicroZoneSlaAlert,
    ShiftReallocationOrder,
)
from backend.domains.live_video_triage.models import (
    VideoTriageSession,
    TriageDiagnosticFinding,
    TriagePreStageOrder,
    TriageOutcomeMetric,
)
from backend.models.ai import (
    SupportedLanguage,
    UserLanguagePreference,
    AiPrediction,
    AiPredictionHistory,
    AiFeedbackLog,
    RecommendationScore,
    CategoryTranslation,
    ProblemTranslation,
    SolutionTranslation
)

__all__ = [
    'User',
    'Customer',
    'Technician',
    'Admin',
    'TechnicianVerification',
    'PasswordResetToken',
    'RevokedToken',
    'Skill',
    'DeviceCategory',
    'Device',
    'ProblemCategory',
    'Problem',
    'Solution',
    'technician_skills',
    'ServiceArea',
    'Booking',
    'BookingStatusHistory',
    'Inspection',
    'Estimate',
    'EstimateItem',
    'Payment',
    'Review',
    'Complaint',
    'ComplaintUpdate',
    'ComplaintEscalationLog',
    'ComplaintCompensationVoucher',
    'Notification',
    'Reliability',
    'RepairRecord',
    'SLAMonitorIncident',
    'FraudWatchdogIncident',
    'Dispute',
    'DisputeEvidence',
    'DisputeMessage',
    'WarrantyClaim',
    'WarrantyCertificate',
    'WarrantyClaimEvent',
    'ActivityLog',
    'NotificationPreference',
    'CommunicationDispatchLog',
    'EscrowVault',
    'EscrowLedgerEntry',
    'PurchaseOrder',
    'WarehouseTransferManifest',
    'SparePartRecord',
    'PartReservationRecord',
    'InventoryAdjustmentLog',
    'SlotReservation',
    'ContractorTaxProfileRecord',
    'TDSWithholdingRecord',
    'TechnicianShiftLog',
    'DispatchAssignmentLog',
    'SupportTicket',
    'SupportTicketComment',
    'SupportCannedResponse',
    'SupportTicketAuditEvent',
    'ServiceBranch',
    'BranchStaffAssignment',
    'BranchCapacityWindow',
    'BranchRoyaltySettlement',
    'BranchEscalationTransfer',
    'AMCPlan',
    'AMCSubscription',
    'AMCVisitSchedule',
    'AMCRenewalEvent',
    'B2BAccount',
    'FacilitySite',
    'FacilityAsset',
    'CommercialWorkOrder',
    'B2BConsolidatedInvoice',
    'QAAuditTemplate',
    'QAInspectionRun',
    'CAPAReworkOrder',
    'TechnicianQualityHold',
    'CustomerAppliance',
    'ApplianceServiceEvent',
    'ApplianceOwnershipTransfer',
    'EWasteTradeInQuote',
    'CreditDebitNote',
    'RefundDisbursementBatch',
    'GatewayChargebackCase',
    'BankStatementMatch',
    'ProtectionPolicy',
    'InsuranceClaim',
    'RMAReturnOrder',
    'VendorRMACreditNote',
    'AcademyCourse',
    'TechnicianEnrollment',
    'PracticalSignoff',
    'ToolkitAsset',
    'ToolkitCalibrationLog',
    'PartnerIntegrationClient',
    'WebhookEndpoint',
    'WebhookDeliveryLog',
    'ERPSyncJob',
    'SerializedPartUnit',
    'VanTrunkAllocation',
    'PartCustodyEvent',
    'QuarantineDefectHold',
    'RFQRequisition',
    'VendorRFQBid',
    'ProcurementBidAward',
    'SupplierRateContract',
    'WarehouseBinSlot',
    'GoodsReceiptNote',
    'DockQCInspection',
    'ReceiptVarianceClaim',
    'SupplierProfile',
    'SupplierDeliveryMetric',
    'SupplierCAPAAction',
    'SpareDemandProfile',
    'DemandForecastRun',
    'AutoReplenishmentProposal',
    'TechnicianShiftAssignment',
    'LeaveCompOffRequest',
    'ShiftSwapRequest',
    'IncentiveRuleTier',
    'TechnicianAdjustmentEntry',
    'MonthlyPayoutSlip',
    'LoyaltyWallet',
    'CoinLedgerTransaction',
    'ReferralAttribution',
    'RewardVoucher',
    'PromoCampaign',
    'CampaignCouponCode',
    'PromoRedemptionLog',
    'CustomerSavedAddress',
    'HouseholdDelegate',
    'BookingPreferenceTemplate',
    'CommsTemplate',
    'CommsTemplateVariant',
    'CommsRenderAuditLog',
    'SlaPolicyRule',
    'SlaEscalationEvent',
    'SlaBreachWaiver',
    'WorkflowRuleDefinition',
    'WorkflowExecutionRun',
    'SavedReportFilter',
    'ScheduledBriefingJob',
    'AsyncExportArtifact',
    'CustomerCohortSnapshot',
    'CategoryMarginWaterfall',
    'TechnicianUnitEconomics',
    'CsatSurveyTemplate',
    'PostRepairSurveyResponse',
    'ReviewModerationTicket',
    'DetractorRecoveryAction',
    'TelemetryGeofenceZone',
    'TechnicianCheckinPing',
    'EtaDriftForecast',
    'OnSiteSafetyChecklist',
    'QuotePackageBundle',
    'QuoteOptionTier',
    'QuoteCounterOffer',
    'QuoteLockRevision',
    'RolePermissionMatrix',
    'UserScopedGrant',
    'MakerCheckerRequest',
    'SensitiveAccessAudit',
    'WarrantyReservePool',
    'RepeatDefectCluster',
    'FreeRevisitDispatch',
    'TechnicianReworkChargeback',
    'HouseholdApplianceAsset',
    'ApplianceErrorTelemetry',
    'PredictivePmSchedule',
    'RepairReplaceEvaluation',
    'DispatchWavePlan',
    'TechnicianRouteStop',
    'EmergencySlotInsertion',
    'MileageFuelClaim',
    'GstHsnSacCatalog',
    'GstTaxInvoiceLedger',
    'Gstr1FilingBatch',
    'GstItcCreditAdjustment',
    'OemPartAuthenticitySeal',
    'ManufacturerRecallCampaign',
    'RefrigerantCylTracking',
    'PartRecallClaim',
    'ServiceSloDefinition',
    'CircuitBreakerState',
    'DbBackupVerificationRun',
    'SreIncidentRunbook',
    'SplitPayoutInstruction',
    'SettlementBatchRun',
    'TechnicianHoldbackReserve',
    'PayoutRetryQueueItem',
    'CertificationTrack',
    'TechnicianSkillLicense',
    'MentorRideAlongAssessment',
    'DispatchEligibilityCheckLog',
    'MembershipPlan',
    'CustomerSubscription',
    'SubscriptionBenefitRedemption',
    'SubscriptionDunningAttempt',
    'DynamicPricingRule',
    'PricingRebateVoucher',
    'PricingQuoteSimulation',
    'PricingSurgeOverride',
    'VendorCatalogItem',
    'VendorStockReservation',
    'PartSubstitutionRule',
    'ThreeWayMatchAudit',
    'VelocityThresholdRule',
    'FraudAnomalySignal',
    'DeviceFingerprintLedger',
    'FraudPayoutHold',
    'PartnerApplication',
    'PartnerKycDocument',
    'PartnerBackgroundCheck',
    'StarterKitAssignment',
    'SopChecklistTemplate',
    'SopTemplateStep',
    'BookingChecklistExecution',
    'ChecklistStepObservation',
    'TechnicianFloatLimit',
    'CodCollectionEntry',
    'CodDepositBatch',
    'CodShortfallAdjustment',
    'CannedQuickReply',
    'BookingChatThread',
    'ThreadMessage',
    'ChatSlaEscalation',
    'TechnicianVehicle',
    'VehicleServiceLog',
    'EvChargeSession',
    'VehicleComplianceAlert',
    'HolidayCalendarEvent',
    'StandbyRosterSlot',
    'ZoneCapacityQuota',
    'HolidayCapacityReservation',
    'SpareReturnAuthorization',
    'ReturnHubInspection',
    'TechnicianCreditMemo',
    'DefectiveVendorClaim',
    'GrievanceTicket',
    'GoodwillCompensation',
    'GrievanceRootCause',
    'RegulatoryNoticeTracker',
    'DataRetentionPolicy',
    'UserConsentReceipt',
    'DataSubjectRequest',
    'RetentionPurgeLog',
    'ApplianceSymptom',
    'FaultDiagnosisNode',
    'DiagnosticOutcomeLog',
    'DiagnosticRepairTip',
    'RewardMilestoneTier',
    'TechnicianBadgeAward',
    'MilestoneBonusPayout',
    'TechnicianStreakRecord',
    'CustomerTaxInvoice',
    'InvoiceLineItem',
    'InvoiceCreditNote',
    'InvoiceDeliveryLog',
    'PincodeFeasibilityLead',
    'WaitlistDemandSignal',
    'ZoneLaunchBudget',
    'ZoneGoLiveGate',
    'AlertRoutingPolicy',
    'OnCallShiftRoster',
    'OperationalIncident',
    'IncidentPageDelivery',
    'RefurbishIntakeUnit',
    'RefurbishWorkOrder',
    'RefurbishQcCertificate',
    'RefurbishResaleListing',
    'ReminderCadenceRule',
    'ScheduledReminderJob',
    'ReminderConfirmationLog',
    'CustomerReminderPreference',
    'PayoutDisputeTicket',
    'DisputeEvidenceAttachment',
    'SettlementAdjustmentEntry',
    'DisputeAuditLog',
    'CatalogServicePackage',
    'SeasonalServiceBundle',
    'BundlePackageItem',
    'CatalogBundleOrder',
    'AmcRenewalRule',
    'AmcExpirationCandidate',
    'AmcRenewalQuote',
    'AmcRenewalConversionLog',
    'HubStockBalance',
    'InterHubTransferOrder',
    'GatepassDispatchManifest',
    'TransferReceivingAudit',
    'TechnicianPpeKit',
    'PpeSafetyInspection',
    'ToolCalibrationLog',
    'SafetyDispatchLockout',
    'AmbassadorTierConfig',
    'CustomerReferralCode',
    'ReferralAttributionEvent',
    'ReferralRewardCredit',
    'WebhookSubscriptionEndpoint',
    'WebhookDeliveryJob',
    'WebhookAttemptTrace',
    'WebhookReplayAudit',
    'OemRecallBulletin',
    'RecalledCustomerAsset',
    'RecallSafetyDispatch',
    'OemRecallClaim',
    'B2bSlaContractPolicy',
    'B2bMonthlySlaScorecard',
    'B2bSlaCreditNote',
    'B2bSlaBreachTicket',
    'SupportQaRubric',
    'SupportCallAudit',
    'AgentCoachingAction',
    'QaCalibrationSession',
    'RegionalWeatherSignal',
    'SpareBufferOverride',
    'EmergencyReplenishTrigger',
    'SpikeStockoutSaveLog',
    'MentorApprenticePairing',
    'MentorshipShadowSession',
    'ApprenticeReadinessScore',
    'MentorStipendLedger',
    'DigitalWarrantyPasscard',
    'WarrantyTransferRecord',
    'WarrantyPreClaimCheck',
    'WarrantyCoveragePerk',
    'SlotCapacityGate',
    'OverflowWaitlistEntry',
    'RescheduleIncentiveVoucher',
    'HubLoadShedEvent',
    'TdsChallanBatch',
    'TdsTechnicianAllocation',
    'Form16ACertificate',
    'GstCreditReconcileLog',
    'CustomerHealthSnapshot',
    'ChurnSignalEvent',
    'ProactiveRetentionOffer',
    'RetentionOutcomeLog',
    'KbSafetyArticle',
    'ApplianceErrorCodeIndex',
    'KbArticleFeedbackVote',
    'KbTranslationVariant',
    'EwastePickupRequest',
    'AuthorizedRecyclerManifest',
    'GreenCreditReward',
    'EcoComplianceCertificate',
    'PromoCampaignCap',
    'PromoBurnLedger',
    'CircuitBreakerTrip',
    'CouponLockRule',
    'MicroZoneSlaBucket',
    'DispatchLatencySample',
    'MicroZoneSlaAlert',
    'ShiftReallocationOrder',
    'VideoTriageSession',
    'TriageDiagnosticFinding',
    'TriagePreStageOrder',
    'TriageOutcomeMetric',
    'SupportedLanguage',
    'UserLanguagePreference',
    'AiPrediction',
    'AiPredictionHistory',
    'AiFeedbackLog',
    'RecommendationScore',
    'CategoryTranslation',
    'ProblemTranslation',
    'SolutionTranslation'
]

