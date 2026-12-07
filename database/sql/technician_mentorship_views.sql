-- FixConnect Technician Mentorship Summary View
CREATE OR REPLACE VIEW vw_mentorship_readiness_summary AS
SELECT
    p.id AS pairing_id,
    p.pairing_ref,
    p.mentor_tech_id,
    p.apprentice_tech_id,
    p.appliance_track,
    p.target_sessions,
    p.completed_sessions,
    p.status,
    COALESCE(r.avg_mentor_score, 0.0) AS avg_mentor_score,
    COALESCE(r.ready_for_solo, 0) AS ready_for_solo,
    COALESCE(SUM(st.stipend_inr), 0.0) AS total_stipend_inr
FROM tm_pairings p
LEFT JOIN tm_readiness_scores r ON r.pairing_id = p.id
LEFT JOIN tm_mentor_stipends st ON st.pairing_id = p.id
GROUP BY p.id, p.pairing_ref, p.mentor_tech_id, p.apprentice_tech_id,
         p.appliance_track, p.target_sessions, p.completed_sessions, p.status,
         r.avg_mentor_score, r.ready_for_solo;
