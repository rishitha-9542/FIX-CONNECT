"""
FIXCONNECT - Knowledge Base CMS Validators
"""


class KnowledgeBaseError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_article_payload(title, appliance_type, safety_warning, summary_text):
    clean_title = (title or '').strip()
    appliance = (appliance_type or '').strip().upper()
    warning = (safety_warning or '').strip()
    summary = (summary_text or '').strip()
    if len(clean_title) < 4 or not appliance or not warning or not summary:
        raise KnowledgeBaseError('Title, appliance type, summary and safety warning are required')
    return clean_title, appliance, warning, summary
