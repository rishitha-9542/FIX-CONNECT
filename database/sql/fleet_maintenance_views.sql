-- FIXCONNECT Fleet Compliance & Maintenance Cost Views

CREATE VIEW IF NOT EXISTS vw_fleet_compliance_summary AS
SELECT
    vehicle_type,
    compliance_status,
    COUNT(id) AS vehicle_count,
    ROUND(AVG(odometer_km), 0) AS avg_odometer_km
FROM flt_vehicles
GROUP BY vehicle_type, compliance_status;
