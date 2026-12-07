-- FIXCONNECT Technician Milestone Rewards & Leaderboard Views

CREATE VIEW IF NOT EXISTS vw_technician_reward_leaderboard AS
SELECT
    technician_id,
    COUNT(id) AS badges_earned,
    SUM(points_awarded) AS total_points
FROM trw_technician_badges
GROUP BY technician_id;
