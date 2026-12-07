-- FIXCONNECT Domain 33: GST Compliance & GSTR-1 Returns Views

CREATE OR REPLACE VIEW v_gc_monthly_tax_liability AS
SELECT
    filing_period,
    COUNT(*) AS issued_invoices,
    ROUND(SUM(taxable_value_inr), 2) AS total_taxable_inr,
    ROUND(SUM(cgst_inr), 2) AS total_cgst_inr,
    ROUND(SUM(sgst_inr), 2) AS total_sgst_inr,
    ROUND(SUM(igst_inr), 2) AS total_igst_inr,
    ROUND(SUM(total_invoice_inr), 2) AS gross_billed_inr
FROM gc_tax_invoices
WHERE status = 'ISSUED'
GROUP BY filing_period
ORDER BY filing_period DESC;

CREATE OR REPLACE VIEW v_gc_hsn_outward_supply AS
SELECT
    hsn_sac_code,
    supply_category,
    COUNT(*) AS invoice_count,
    ROUND(SUM(taxable_value_inr), 2) AS taxable_value_inr,
    ROUND(SUM(cgst_inr + sgst_inr + igst_inr), 2) AS total_gst_inr
FROM gc_tax_invoices
WHERE status = 'ISSUED'
GROUP BY hsn_sac_code, supply_category
ORDER BY taxable_value_inr DESC;

CREATE OR REPLACE VIEW v_gc_itc_credit_summary AS
SELECT
    filing_period,
    COUNT(*) AS adjustment_count,
    ROUND(SUM(eligible_itc_inr), 2) AS total_eligible_itc_inr
FROM gc_itc_adjustments
WHERE status = 'CLAIMED'
GROUP BY filing_period
ORDER BY filing_period DESC;
