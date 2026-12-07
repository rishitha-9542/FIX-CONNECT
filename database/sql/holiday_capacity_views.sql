-- FIXCONNECT Holiday Surge Capacity & Overtime Commitment Views

CREATE VIEW IF NOT EXISTS vw_holiday_zone_utilization AS
SELECT
    e.event_name,
    q.zone_code,
    q.max_bookings,
    q.booked_count,
    q.blackout_active
FROM hcap_zone_quotas q
JOIN hcap_calendar_events e ON e.id = q.event_id;
