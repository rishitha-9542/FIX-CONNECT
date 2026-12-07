-- FixConnect Slot Surge Pressure View
CREATE OR REPLACE VIEW vw_slot_surge_pressure AS
SELECT
    g.id AS gate_id,
    g.gate_ref,
    g.hub_code,
    g.slot_window,
    g.max_bookings,
    g.booked_count,
    g.throttle_mode,
    COUNT(DISTINCT q.id) AS waitlist_count,
    COUNT(DISTINCT v.id) AS vouchers_issued
FROM sst_capacity_gates g
LEFT JOIN sst_overflow_queue q ON q.gate_id = g.id
LEFT JOIN sst_reschedule_vouchers v ON v.waitlist_id = q.id
GROUP BY g.id, g.gate_ref, g.hub_code, g.slot_window,
         g.max_bookings, g.booked_count, g.throttle_mode;
