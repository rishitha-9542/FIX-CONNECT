-- FIXCONNECT Support Chat Ops & Escalation Summary Views

CREATE VIEW IF NOT EXISTS vw_support_thread_queue AS
SELECT
    status,
    priority,
    COUNT(id) AS thread_count
FROM cco_support_threads
GROUP BY status, priority;
