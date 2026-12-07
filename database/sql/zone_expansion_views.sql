-- FIXCONNECT City Pincode Expansion Feasibility Views

CREATE VIEW IF NOT EXISTS vw_zone_expansion_pipeline AS
SELECT
    city_name,
    launch_stage,
    COUNT(id) AS pincode_count,
    ROUND(AVG(feasibility_score), 1) AS avg_feasibility_score
FROM zxp_candidate_pincodes
GROUP BY city_name, launch_stage;
