-- FixConnect Digital Warranty Coverage View
CREATE OR REPLACE VIEW vw_digital_warranty_coverage AS
SELECT
    c.id AS card_id,
    c.card_ref,
    c.serial_number,
    c.appliance_type,
    c.owner_user_id,
    c.status,
    COALESCE(p.remaining_claims, 0) AS remaining_claims,
    COALESCE(p.inspection_cap_inr, 199.0) AS inspection_cap_inr,
    COUNT(DISTINCT tr.id) AS transfer_count
FROM dwc_passcards c
LEFT JOIN dwc_coverage_perks p ON p.card_id = c.id
LEFT JOIN dwc_transfer_logs tr ON tr.card_id = c.id
GROUP BY c.id, c.card_ref, c.serial_number, c.appliance_type,
         c.owner_user_id, c.status, p.remaining_claims, p.inspection_cap_inr;
