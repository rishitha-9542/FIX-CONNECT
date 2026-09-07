"""
Audit and ensure every HTML file in FIX CONNECT includes i18n.js
"""
import os
import re

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FRONTEND_DIR = os.path.join(ROOT_DIR, 'frontend')

html_files = []
for dirpath, _, filenames in os.walk(ROOT_DIR):
    # skip .git, .gemini, venv, etc.
    if any(p in dirpath for p in ['.git', '.gemini', 'venv', '__pycache__', '.pytest_cache']):
        continue
    for f in filenames:
        if f.endswith('.html'):
            html_files.append(os.path.join(dirpath, f))

print(f"Total HTML files found: {len(html_files)}")

updated_count = 0
for filepath in html_files:
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    if 'i18n.js' in content:
        continue

    # Calculate relative path to js/i18n.js
    rel_to_frontend = os.path.relpath(FRONTEND_DIR, os.path.dirname(filepath)).replace('\\', '/')
    if rel_to_frontend == '.':
        script_src = 'frontend/js/i18n.js' if os.path.dirname(filepath) == ROOT_DIR else 'js/i18n.js'
    else:
        script_src = f"{rel_to_frontend}/js/i18n.js"

    script_tag = f'  <script src="{script_src}"></script>\n</body>'
    if '</body>' in content:
        new_content = content.replace('</body>', script_tag, 1)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_content)
        updated_count += 1
        print(f"Added i18n.js to {os.path.relpath(filepath, ROOT_DIR)}")

print(f"Updated {updated_count} HTML files with i18n.js.")
