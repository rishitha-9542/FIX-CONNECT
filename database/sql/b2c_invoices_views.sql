-- FIXCONNECT B2C Tax Invoices & GST Collection Views

CREATE VIEW IF NOT EXISTS vw_b2c_gst_monthly_summary AS
SELECT
    place_of_supply_state,
    status,
    COUNT(id) AS invoice_count,
    ROUND(SUM(subtotal_inr), 2) AS taxable_value_inr,
    ROUND(SUM(cgst_inr + sgst_inr), 2) AS total_gst_inr
FROM inv_customer_invoices
GROUP BY place_of_supply_state, status;
