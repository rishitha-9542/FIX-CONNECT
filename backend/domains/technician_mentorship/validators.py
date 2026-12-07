"""
FIXCONNECT - Technician Mentorship Validators
"""

VALID_APPLIANCE_TRACKS = {'AC', 'REFRIGERATOR', 'WASHING_MACHINE', 'MICROWAVE', 'RO_PURIFIER'}
SOLO_READINESS_MIN_SCORE = 8.0
SESSION_STIPEND_INR = 300.0
GRADUATION_BONUS_INR = 1500.0


class MentorshipError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_pairing_payload(mentor_tech_id, apprentice_tech_id, appliance_track, target_sessions):
    if not mentor_tech_id or not apprentice_tech_id or mentor_tech_id == apprentice_tech_id:
        raise MentorshipError('Mentor and apprentice technician IDs must be distinct positive integers')
    track = (appliance_track or '').strip().upper()
    if track not in VALID_APPLIANCE_TRACKS:
        raise MentorshipError(f'Unsupported appliance track: {track}')
    if target_sessions < 1 or target_sessions > 30:
        raise MentorshipError('Target sessions must be between 1 and 30')
    return track


def evaluate_solo_readiness(sessions, target_sessions):
    if not sessions:
        return 0.0, False
    avg_score = round(sum(s.mentor_score for s in sessions) / len(sessions), 2)
    all_safe = all(bool(s.safety_passed) for s in sessions)
    ready = len(sessions) >= target_sessions and avg_score >= SOLO_READINESS_MIN_SCORE and all_safe
    return avg_score, ready
