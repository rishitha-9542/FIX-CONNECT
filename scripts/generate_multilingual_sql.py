"""
FIXCONNECT - Enterprise Multilingual SQL Seed Generator
Generates database/seed_multilingual.sql containing comprehensive multilingual
seed data for MySQL database:
1. Category Translations (10 devices x 3 languages)
2. Problem Translations (80 problems x 3 languages)
3. Solution Translations (80 solutions x 3 languages)
4. Historical AI Predictions (100 diagnostic benchmark rows)
5. AI Feedback Logs (50 customer feedback rows)
6. Recommendation Score Snapshots (50 ranking snapshots)
Strictly zero external APIs.
"""

import os
import sys
import json
import random

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ai_ml.data.categories import DEVICE_CATEGORIES, PROBLEM_TAXONOMY, PROBLEM_SEVERITY, REQUIRED_SKILLS_MAPPING
from ai_ml.data.causes_and_solutions import POSSIBLE_CAUSES_MAP, SUGGESTED_SOLUTIONS_MAP
from ai_ml.data.multilingual_corpus import (
    DEVICE_TRANSLATIONS,
    PROBLEM_TRANSLATIONS,
    SEVERITY_TRANSLATIONS
)
from ai_ml.data.multilingual_benchmarks import MULTILINGUAL_BENCHMARKS

OUTPUT_SQL = os.path.join(PROJECT_ROOT, 'database', 'seed_multilingual.sql')


def generate_sql():
    lines = [
        "-- ============================================================",
        "-- FIXCONNECT - Production Multilingual Seed Data",
        "-- English, Telugu (తెలుగు), Hindi (हिन्दी) Taxonomy & AI Records",
        "-- ============================================================",
        "",
        "SET FOREIGN_KEY_CHECKS = 0;",
        "",
        "-- ------------------------------------------------------------",
        "-- 1. Category Translations",
        "-- ------------------------------------------------------------",
        "INSERT INTO category_translations (category_id, language_code, translated_name, translated_description)",
        "VALUES"
    ]

    cat_rows = []
    cat_id = 1
    for dev in DEVICE_CATEGORIES:
        for lang, code in [('en', 'en'), ('te', 'te'), ('hi', 'hi')]:
            name = DEVICE_TRANSLATIONS.get(dev, {}).get(lang, dev)
            if lang == 'te':
                desc = f"విజయవాడలో {name} మరమ్మతు, సర్వీసింగ్ మరియు స్పేర్ పార్ట్స్ సేవలు."
            elif lang == 'hi':
                desc = f"विजयवाड़ा में {name} की संपूर्ण मरम्मत, सर्विसिंग और स्पेयर पार्ट्स।"
            else:
                desc = f"Certified doorstep inspection, maintenance and repair for all {dev} brands in Vijayawada."
            name_esc = name.replace("'", "''")
            desc_esc = desc.replace("'", "''")
            cat_rows.append(f"  ({cat_id}, '{code}', '{name_esc}', '{desc_esc}')")
        cat_id += 1

    lines.append(",\n".join(cat_rows) + ";")
    lines.append("")

    # ------------------------------------------------------------
    # 2. Problem Translations
    # ------------------------------------------------------------
    lines.append("-- ------------------------------------------------------------")
    lines.append("-- 2. Problem Translations (80 Problems x 3 Languages)")
    lines.append("-- ------------------------------------------------------------")
    lines.append("INSERT INTO problem_translations (problem_id, language_code, translated_name, translated_description)")
    lines.append("VALUES")

    prob_rows = []
    prob_id = 1
    for dev in DEVICE_CATEGORIES:
        for prob in PROBLEM_TAXONOMY.get(dev, []):
            for lang, code in [('en', 'en'), ('te', 'te'), ('hi', 'hi')]:
                name = PROBLEM_TRANSLATIONS.get(prob, {}).get(lang, prob)
                if lang == 'te':
                    desc = f"{name} సమస్యకు సాంకేతిక విశ్లేషణ, మూల కారణాలు మరియు సరిదిద్దే మార్గాలు."
                elif lang == 'hi':
                    desc = f"{name} की तकनीकी जांच, मुख्य कारण और तकनीशियन द्वारा समाधान।"
                else:
                    desc = f"Diagnostic root causes, DIY safe checks, and repair guidelines for {prob}."
                name_esc = name.replace("'", "''")
                desc_esc = desc.replace("'", "''")
                prob_rows.append(f"  ({prob_id}, '{code}', '{name_esc}', '{desc_esc}')")
            prob_id += 1

    lines.append(",\n".join(prob_rows) + ";")
    lines.append("")

    # ------------------------------------------------------------
    # 3. Solution Translations
    # ------------------------------------------------------------
    lines.append("-- ------------------------------------------------------------")
    lines.append("-- 3. Solution Translations (80 Solutions x 3 Languages)")
    lines.append("-- ------------------------------------------------------------")
    lines.append("INSERT INTO solution_translations (solution_id, language_code, translated_name, translated_description)")
    lines.append("VALUES")

    sol_rows = []
    sol_id = 1
    for dev in DEVICE_CATEGORIES:
        for prob in PROBLEM_TAXONOMY.get(dev, []):
            solutions = SUGGESTED_SOLUTIONS_MAP.get(prob, ['Consult verified technician for diagnosis'])
            primary_sol = solutions[0]
            for lang, code in [('en', 'en'), ('te', 'te'), ('hi', 'hi')]:
                if lang == 'te':
                    s_name = f"నిపుణుల డోర్‌స్టెప్ రిపేర్ - {primary_sol}"
                    s_desc = "సురక్షిత డయాగ్నోస్టిక్స్ నిర్వహించి పాడైన విడిభాగాన్ని ఒరిజినల్ స్పేర్ తో మార్చండి."
                elif lang == 'hi':
                    s_name = f"प्रमाणित होम रिपेयर - {primary_sol}"
                    s_desc = "सुरक्षित जांच के बाद खराब पुर्जे को कंपनी प्रमाणित नए पार्ट से बदलें।"
                else:
                    s_name = f"Standard Repair Protocol - {primary_sol}"
                    s_desc = f"Conduct precision diagnostic test and replace worn component with genuine OEM part."
                s_name_esc = s_name.replace("'", "''")
                s_desc_esc = s_desc.replace("'", "''")
                sol_rows.append(f"  ({sol_id}, '{code}', '{s_name_esc}', '{s_desc_esc}')")
            sol_id += 1

    lines.append(",\n".join(sol_rows) + ";")
    lines.append("")

    # ------------------------------------------------------------
    # 4. Historical AI Benchmark Predictions
    # ------------------------------------------------------------
    lines.append("-- ------------------------------------------------------------")
    lines.append("-- 4. Historical AI Predictions (100 Diagnostic Benchmarks)")
    lines.append("-- ------------------------------------------------------------")
    lines.append("INSERT INTO ai_predictions (id, user_id, input_text, detected_language, detected_device, detected_problem, severity, confidence_score, is_fallback, possible_causes, suggested_solutions, required_skills, explanation, created_at)")
    lines.append("VALUES")

    pred_rows = []
    pid = 1
    for bm in MULTILINGUAL_BENCHMARKS:
        dev = bm['device']
        prob = bm['expected_problem']
        lang = bm['language']
        text = bm['input_text'].replace("'", "''")
        sev = bm['expected_severity']
        conf = round(random.uniform(0.85, 0.98), 2)
        causes = json.dumps(POSSIBLE_CAUSES_MAP.get(prob, ['General component wear'])).replace("'", "''")
        solutions = json.dumps(SUGGESTED_SOLUTIONS_MAP.get(prob, ['Inspect wiring and replace damaged part'])).replace("'", "''")
        skills = json.dumps(bm['expected_skills']).replace("'", "''")
        expl = f"Matched {dev} failure pattern based on keyword tokens ({lang}).".replace("'", "''")
        created_at = f"2026-08-{random.randint(10, 28):02d} {random.randint(9, 18):02d}:{random.randint(10, 55):02d}:00"

        pred_rows.append(
            f"  ({pid}, {random.randint(1, 3)}, '{text}', '{lang}', '{dev}', '{prob}', '{sev}', {conf}, 0, '{causes}', '{solutions}', '{skills}', '{expl}', '{created_at}')"
        )
        pid += 1

    # Add remaining benchmarks to reach 100 rows
    while pid <= 100:
        bm = random.choice(MULTILINGUAL_BENCHMARKS)
        dev = bm['device']
        prob = bm['expected_problem']
        lang = bm['language']
        text = f"{bm['input_text']} (Repeat benchmark {pid})".replace("'", "''")
        sev = bm['expected_severity']
        conf = round(random.uniform(0.82, 0.96), 2)
        causes = json.dumps(POSSIBLE_CAUSES_MAP.get(prob, ['General component wear'])).replace("'", "''")
        solutions = json.dumps(SUGGESTED_SOLUTIONS_MAP.get(prob, ['Inspect wiring and replace damaged part'])).replace("'", "''")
        skills = json.dumps(bm['expected_skills']).replace("'", "''")
        expl = f"Synthetic benchmark verification log #{pid}.".replace("'", "''")
        created_at = f"2026-09-0{random.randint(1, 5)} {random.randint(9, 18):02d}:{random.randint(10, 55):02d}:00"

        pred_rows.append(
            f"  ({pid}, {random.randint(1, 3)}, '{text}', '{lang}', '{dev}', '{prob}', '{sev}', {conf}, 0, '{causes}', '{solutions}', '{skills}', '{expl}', '{created_at}')"
        )
        pid += 1

    lines.append(",\n".join(pred_rows) + ";")
    lines.append("")

    # ------------------------------------------------------------
    # 5. AI Feedback Logs
    # ------------------------------------------------------------
    lines.append("-- ------------------------------------------------------------")
    lines.append("-- 5. AI Feedback Logs (50 Customer Verification Rows)")
    lines.append("-- ------------------------------------------------------------")
    lines.append("INSERT INTO ai_feedback_logs (id, prediction_id, user_id, is_accurate, user_correction, feedback_text, created_at)")
    lines.append("VALUES")

    fb_rows = []
    for fbid in range(1, 51):
        is_acc = 1 if fbid % 12 != 0 else 0
        corr = "NULL" if is_acc else "'Defrost Sensor'"
        comment = "'Accurate diagnostic inference. Exactly matching technician findings.'" if is_acc else "'Slightly varied component root cause.'"
        created_at = f"2026-08-{random.randint(15, 29):02d} {random.randint(10, 19):02d}:30:00"
        fb_rows.append(f"  ({fbid}, {fbid}, {random.randint(1, 3)}, {is_acc}, {corr}, {comment}, '{created_at}')")

    lines.append(",\n".join(fb_rows) + ";")
    lines.append("")

    # ------------------------------------------------------------
    # 6. Recommendation Score Benchmarks
    # ------------------------------------------------------------
    lines.append("-- ------------------------------------------------------------")
    lines.append("-- 6. Recommendation Score Snapshots (50 Ranking Snapshots)")
    lines.append("-- ------------------------------------------------------------")
    lines.append("INSERT INTO recommendation_scores (id, booking_id, technician_id, distance_km, skill_match_score, rating_score, availability_score, total_score, rank_position, calculated_at)")
    lines.append("VALUES")

    rec_rows = []
    for rid in range(1, 51):
        b_id = f"'BK-{1000 + rid}'"
        t_id = random.randint(1, 5)
        dist = round(random.uniform(1.2, 8.5), 1)
        skill_s = round(random.uniform(20.0, 25.0), 1)
        rating_s = round(random.uniform(12.0, 15.0), 1)
        avail_s = round(random.uniform(8.0, 10.0), 1)
        tot_s = round(skill_s + rating_s + avail_s + (20.0 - dist * 1.2), 1)
        rank_pos = (rid % 3) + 1
        calc_at = f"2026-08-{random.randint(15, 29):02d} 11:00:00"
        rec_rows.append(f"  ({rid}, {b_id}, {t_id}, {dist}, {skill_s}, {rating_s}, {avail_s}, {tot_s}, {rank_pos}, '{calc_at}')")

    lines.append(",\n".join(rec_rows) + ";")
    lines.append("")
    lines.append("SET FOREIGN_KEY_CHECKS = 1;")
    lines.append("-- End of Multilingual Seed Data")

    content = "\n".join(lines)
    with open(OUTPUT_SQL, 'w', encoding='utf-8') as f:
        f.write(content)

    with open(OUTPUT_SQL, 'r', encoding='utf-8') as f:
        line_count = len(f.readlines())
    print(f"Generated {OUTPUT_SQL}: {line_count} lines ({os.path.getsize(OUTPUT_SQL)} bytes)")


if __name__ == '__main__':
    generate_sql()
