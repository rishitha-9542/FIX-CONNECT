-- FixConnect Knowledge Base Error Lookup View
CREATE OR REPLACE VIEW vw_kb_error_lookup AS
SELECT
    e.id AS error_id,
    e.brand_name,
    e.appliance_type,
    e.error_code,
    e.diagnosis_hint,
    e.requires_technician,
    a.slug AS article_slug,
    a.title AS article_title,
    COALESCE(a.helpful_votes, 0) AS helpful_votes
FROM kbc_error_codes e
LEFT JOIN kbc_articles a ON a.id = e.article_id;
