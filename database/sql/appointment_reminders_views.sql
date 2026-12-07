-- FIXCONNECT Appointment Reminder Delivery & Quiet-Hours Views

CREATE VIEW IF NOT EXISTS vw_reminder_channel_breakdown AS
SELECT
    channel_used,
    status,
    COUNT(id) AS job_count
FROM arm_scheduled_jobs
GROUP BY channel_used, status;
