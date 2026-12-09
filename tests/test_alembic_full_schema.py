"""
Verifies full Alembic migration chain (20261203_01 -> 20261204_05) upgrade/downgrade
roundtrips on SQLite and validates ORM metadata parity across all tables.
"""

import os
from alembic import command
from alembic.config import Config as AlembicConfig
import sqlalchemy as sa

from backend.extensions import db
from backend.utils.schema_audit import audit_metadata_parity


def test_alembic_full_schema_roundtrip_and_orm_parity(tmp_path, app):
    db_file = tmp_path / "alembic_schema_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    alembic_cfg = AlembicConfig(os.path.join(repo_root, "alembic.ini"))
    alembic_cfg.set_main_option("script_location", os.path.join(repo_root, "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    # Upgrade to head on empty DB -> verifies all 5 revisions cleanly apply
    command.upgrade(alembic_cfg, "head")
    engine = sa.create_engine(db_url)
    tables_after_up = set(sa.inspect(engine).get_table_names())
    expected_migrated_tables = {
        "disputes",
        "complaint_escalation_logs",
        "complaint_compensation_vouchers",
        "warranty_certificates",
        "sla_monitor_incidents",
        "fraud_watchdog_incidents",
        "password_reset_tokens",
        "revoked_tokens",
        "escrow_vaults",
        "escrow_ledger_entries",
        "contractor_tax_profiles",
        "tds_withholding_entries",
        "notification_preferences",
        "communication_dispatch_logs",
        "purchase_orders",
        "warehouse_transfer_manifests",
        "spare_parts",
        "part_reservations",
        "inventory_adjustment_logs",
        "slot_reservations",
        "technician_shift_logs",
        "dispatch_assignment_logs",
        "support_tickets",
        "support_ticket_comments",
        "support_canned_responses",
        "support_ticket_audit_events",
        "service_branches",
        "branch_staff_assignments",
        "branch_capacity_windows",
        "branch_royalty_settlements",
        "branch_escalation_transfers",
        "amc_plans",
        "amc_subscriptions",
        "amc_visit_schedules",
        "amc_renewal_events",
        "b2b_accounts",
        "facility_sites",
        "facility_assets",
        "b2b_consolidated_invoices",
        "commercial_work_orders",
        "qa_audit_templates",
        "qa_inspection_runs",
        "capa_rework_orders",
        "technician_quality_holds",
        "customer_appliances",
        "appliance_service_events",
        "appliance_ownership_transfers",
        "ewaste_trade_in_quotes",
        "finance_credit_debit_notes",
        "finance_refund_batches",
        "finance_chargebacks",
        "finance_bank_statement_matches",
        "insurance_protection_policies",
        "insurance_claims",
        "oem_rma_orders",
        "oem_rma_credit_notes",
        "academy_courses",
        "academy_enrollments",
        "academy_practical_signoffs",
        "academy_toolkit_assets",
        "academy_toolkit_calibration_logs",
        "hub_partner_clients",
        "hub_webhook_endpoints",
        "hub_webhook_deliveries",
        "hub_erp_sync_jobs",
        "parts_serialized_units",
        "parts_van_trunk_allocations",
        "parts_custody_events",
        "parts_quarantine_holds",
        "proc_rfq_requisitions",
        "proc_vendor_bids",
        "proc_bid_awards",
        "proc_rate_contracts",
        "wh_bin_slots",
        "wh_goods_receipt_notes",
        "wh_dock_qc_inspections",
        "wh_receipt_variance_claims",
        "sup_supplier_profiles",
        "sup_delivery_metrics",
        "sup_capa_actions",
        "fc_spare_demand_profiles",
        "fc_demand_forecast_runs",
        "fc_replenishment_proposals",
        "wf_shift_assignments",
        "wf_leave_compoff_requests",
        "wf_shift_swap_requests",
        "pay_incentive_tiers",
        "pay_adjustment_entries",
        "pay_monthly_slips",
        "loy_wallets",
        "loy_coin_transactions",
        "loy_referrals",
        "loy_vouchers",
        "cmp_promo_campaigns",
        "cmp_coupon_codes",
        "cmp_redemption_logs",
        "cp_saved_addresses",
        "cp_household_delegates",
        "cp_booking_templates",
        "cmt_templates",
        "cmt_template_variants",
        "cmt_render_audit_logs",
        "sla_policy_rules",
        "sla_escalation_events",
        "sla_breach_waivers",
        "wfl_rule_definitions",
        "wfl_execution_runs",
        "exp_saved_filters",
        "exp_scheduled_jobs",
        "exp_export_artifacts",
        "bi_customer_cohorts",
        "bi_margin_waterfalls",
        "bi_tech_economics",
        "cf_survey_templates",
        "cf_survey_responses",
        "cf_review_moderations",
        "cf_detractor_recoveries",
        "ft_geofence_zones",
        "ft_checkin_pings",
        "ft_eta_forecasts",
        "ft_safety_checklists",
        "qn_package_bundles",
        "qn_option_tiers",
        "qn_counter_offers",
        "qn_lock_revisions",
        "rg_role_permissions",
        "rg_user_grants",
        "rg_maker_checker_requests",
        "rg_sensitive_audits",
        "wc_reserve_pools",
        "wc_defect_clusters",
        "wc_revisit_dispatches",
        "wc_rework_chargebacks",
        "al_appliance_assets",
        "al_error_telemetry",
        "al_pm_schedules",
        "al_repair_evaluations",
        "ro_wave_plans",
        "ro_route_stops",
        "ro_emergency_insertions",
        "ro_mileage_claims",
        "gc_hsn_sac_catalog",
        "gc_tax_invoices",
        "gc_gstr1_batches",
        "gc_itc_adjustments",
        "pw_authenticity_seals",
        "pw_recall_campaigns",
        "pw_refrigerant_logs",
        "pw_recall_claims",
        "dr_slo_definitions",
        "dr_circuit_breakers",
        "dr_backup_runs",
        "dr_incident_runbooks",
        "es_settlement_batches",
        "es_split_instructions",
        "es_holdback_reserves",
        "es_payout_retries",
        "sc_cert_tracks",
        "sc_tech_licenses",
        "sc_mentor_assessments",
        "sc_eligibility_checks",
        "sub_membership_plans",
        "sub_customer_subscriptions",
        "sub_benefit_redemptions",
        "sub_dunning_attempts",
        "dpr_pricing_rules",
        "dpr_rebate_vouchers",
        "dpr_quote_simulations",
        "dpr_surge_overrides",
        "vps_vendor_catalog_items",
        "vps_stock_reservations",
        "vps_substitution_rules",
        "vps_three_way_matches",
        "frd_velocity_rules",
        "frd_anomaly_signals",
        "frd_device_fingerprints",
        "frd_payout_holds",
        "pob_applications",
        "pob_kyc_documents",
        "pob_bgv_checks",
        "pob_kit_assignments",
        "chk_sop_templates",
        "chk_template_items",
        "chk_job_executions",
        "chk_step_observations",
        "cod_float_limits",
        "cod_collection_entries",
        "cod_deposit_batches",
        "cod_shortfall_adjustments",
        "cco_canned_replies",
        "cco_support_threads",
        "cco_thread_messages",
        "cco_sla_escalations",
        "flt_vehicles",
        "flt_service_logs",
        "flt_ev_charge_sessions",
        "flt_compliance_alerts",
        "hcap_calendar_events",
        "hcap_standby_rosters",
        "hcap_zone_quotas",
        "hcap_slot_reservations",
        "spr_return_authorizations",
        "spr_hub_inspections",
        "spr_credit_memos",
        "spr_defective_batch_flags",
        "esc_grievance_tickets",
        "esc_goodwill_credits",
        "esc_root_cause_logs",
        "esc_regulatory_notices",
        "aud_retention_policies",
        "aud_consent_receipts",
        "aud_dsar_requests",
        "aud_purge_executions",
        "dkg_symptom_codes",
        "dkg_fault_hypotheses",
        "dkg_field_outcomes",
        "dkg_troubleshooting_tips",
        "trw_milestone_tiers",
        "trw_technician_badges",
        "trw_bonus_payouts",
        "trw_streak_snapshots",
        "inv_customer_invoices",
        "inv_invoice_lines",
        "inv_credit_notes",
        "inv_dispatch_logs",
        "zxp_candidate_pincodes",
        "zxp_demand_probes",
        "zxp_launch_budgets",
        "zxp_readiness_gates",
        "alr_routing_policies",
        "alr_oncall_shifts",
        "alr_incidents",
        "alr_paging_deliveries",
        "drc_intake_units",
        "drc_work_orders",
        "drc_qc_certificates",
        "drc_resale_listings",
        "arm_cadence_rules",
        "arm_scheduled_jobs",
        "arm_customer_responses",
        "arm_opt_out_prefs",
        "sdp_dispute_tickets",
        "sdp_evidence_items",
        "sdp_ledger_adjustments",
        "sdp_payout_holds_log",
        "cat_service_packages",
        "cat_seasonal_bundles",
        "cat_bundle_items",
        "cat_bundle_quotes",
        "amc_renewal_rules",
        "amc_expiration_candidates",
        "amc_renewal_quotes",
        "amc_conversion_logs",
        "wht_hub_inventories",
        "wht_transfer_orders",
        "wht_gatepass_manifests",
        "wht_receiving_audits",
        "tsg_gear_kits",
        "tsg_inspections",
        "tsg_calibration_logs",
        "tsg_safety_lockouts",
        "crt_ambassador_tiers",
        "crt_referral_links",
        "crt_referral_attributions",
        "crt_wallet_rewards",
        "whk_endpoints",
        "whk_delivery_events",
        "whk_attempt_logs",
        "whk_replay_requests",
        "rec_oem_bulletins",
        "rec_affected_assets",
        "rec_campaign_dispatches",
        "rec_oem_reimbursements",
        "bcs_contract_policies",
        "bcs_monthly_scorecards",
        "bcs_sla_credit_notes",
        "bcs_breach_incidents",
        "cqa_qa_rubrics",
        "cqa_call_audits",
        "cqa_coaching_actions",
        "cqa_calibration_sessions",
        "sds_weather_triggers",
        "sds_buffer_overrides",
        "sds_emergency_pos",
        "sds_stockout_saves",
        "tm_pairings",
        "tm_shadow_sessions",
        "tm_readiness_scores",
        "tm_mentor_stipends",
        "dwc_passcards",
        "dwc_transfer_logs",
        "dwc_preclaim_checks",
        "dwc_coverage_perks",
        "sst_capacity_gates",
        "sst_overflow_queue",
        "sst_reschedule_vouchers",
        "sst_load_shed_events",
        "gtc_challan_batches",
        "gtc_tech_allocations",
        "gtc_form16a_certs",
        "gtc_gst_reconcile_logs",
        "chi_health_snapshots",
        "chi_churn_signals",
        "chi_retention_offers",
        "chi_outcome_logs",
        "kbc_articles",
        "kbc_error_codes",
        "kbc_feedback_votes",
        "kbc_translations",
        "eco_pickup_requests",
        "eco_recycler_manifests",
        "eco_green_credits",
        "eco_compliance_certs",
        "pbc_campaign_caps",
        "pbc_burn_ledger",
        "pbc_circuit_trips",
        "pbc_coupon_locks",
        "dsh_zone_buckets",
        "dsh_latency_samples",
        "dsh_zone_alerts",
        "dsh_shift_reallocs",
        "lvt_triage_sessions",
        "lvt_diagnostic_findings",
        "lvt_part_prestages",
        "lvt_outcome_metrics",
    }
    assert expected_migrated_tables.issubset(tables_after_up)

    # Idempotent re-upgrade on an already migrated DB should be a no-op
    command.upgrade(alembic_cfg, "head")

    # Downgrade cleanly back to base, then re-upgrade to head
    command.downgrade(alembic_cfg, "base")
    tables_after_down = set(sa.inspect(engine).get_table_names())
    for table_name in expected_migrated_tables:
        assert table_name not in tables_after_down

    command.upgrade(alembic_cfg, "head")
    reupgraded_tables = set(sa.inspect(engine).get_table_names())
    assert expected_migrated_tables.issubset(reupgraded_tables)
    engine.dispose()

    # Validate full ORM metadata parity inside Flask app context
    with app.app_context():
        # Prior tests using the `client` fixture call `db.drop_all()` during teardown
        db.create_all()
        report = audit_metadata_parity(db)
        assert report["is_consistent"] is True
        assert report["orm_table_count"] >= 61
        assert report["missing_tables"] == []
        assert report["column_mismatches"] == {}


def test_alembic_upgrade_on_existing_db_preserves_data_and_achieves_parity(tmp_path, app):
    legacy_db = tmp_path / "existing_fixconnect.db"
    db_url = f"sqlite:///{legacy_db.as_posix()}"
    engine = sa.create_engine(db_url)

    # Simulate an existing DB that has core/legacy tables via metadata.create_all
    # but is missing newer PR #3-#17 migration tables and has no alembic_version.
    db.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        for drop_tbl in ("escrow_vaults", "spare_parts", "slot_reservations", "technician_shift_logs"):
            conn.execute(sa.text(f"DROP TABLE IF EXISTS {drop_tbl}"))
        conn.execute(
            sa.text(
                "INSERT INTO users (id, email, password_hash, role, phone, status, created_at, updated_at) "
                "VALUES (9001, 'legacy@fixconnect.local', 'hash', 'CUSTOMER', '9000009001', 'ACTIVE', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )

    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    alembic_cfg = AlembicConfig(os.path.join(repo_root, "alembic.ini"))
    alembic_cfg.set_main_option("script_location", os.path.join(repo_root, "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(alembic_cfg, "head")

    report = audit_metadata_parity(db, engine=engine)
    assert report["is_consistent"] is True
    assert report["missing_tables"] == []
    assert report["column_mismatches"] == {}

    with engine.connect() as conn:
        preserved_email = conn.execute(
            sa.text("SELECT email FROM users WHERE id = 9001")
        ).scalar_one()
        alembic_rev = conn.execute(sa.text("SELECT version_num FROM alembic_version")).scalar_one()
    engine.dispose()

    assert preserved_email == "legacy@fixconnect.local"
    assert alembic_rev == "20261207_78"
