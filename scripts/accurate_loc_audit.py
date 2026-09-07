import os
import glob

IGNORE_DIRS = {'.git', '.pytest_cache', '__pycache__', 'node_modules', 'venv', 'env', '.system_generated', 'scratch', 'locales'}
EXT_MAP = {
    '.py': 'Python',
    '.html': 'HTML',
    '.css': 'CSS',
    '.js': 'JavaScript',
    '.sql': 'SQL'
}

stats = {
    'Python (Backend & AI)': 0,
    'HTML (Frontend Screens)': 0,
    'CSS (Styles & Mobile UI)': 0,
    'JavaScript (Client Architecture)': 0,
    'SQL (Database Schema & Seeds)': 0,
    'Tests (Pytest Suite)': 0
}

file_counts = {k: 0 for k in stats}

def is_ignored(path):
    parts = os.path.normpath(path).split(os.sep)
    for p in parts:
        if p in IGNORE_DIRS or p.startswith('.'):
            return True
    return False

for root, dirs, files in os.walk('.'):
    # filter out ignored dirs in place
    dirs[:] = [d for d in dirs if not is_ignored(os.path.join(root, d))]
    for file in files:
        filepath = os.path.join(root, file)
        if is_ignored(filepath):
            continue
        
        _, ext = os.path.splitext(file)
        if ext not in EXT_MAP:
            continue
            
        lang = EXT_MAP[ext]
        
        # Check if test file
        is_test = 'tests' in os.path.normpath(filepath).split(os.sep)
        
        # Count non-empty, meaningful lines
        meaningful_lines = 0
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    s = line.strip()
                    if s and not s.startswith('#') and not s.startswith('//') and not s.startswith('/*') and not s.startswith('*'):
                        meaningful_lines += 1
        except Exception:
            continue
            
        if is_test:
            stats['Tests (Pytest Suite)'] += meaningful_lines
            file_counts['Tests (Pytest Suite)'] += 1
        elif lang == 'Python':
            stats['Python (Backend & AI)'] += meaningful_lines
            file_counts['Python (Backend & AI)'] += 1
        elif lang == 'HTML':
            stats['HTML (Frontend Screens)'] += meaningful_lines
            file_counts['HTML (Frontend Screens)'] += 1
        elif lang == 'CSS':
            stats['CSS (Styles & Mobile UI)'] += meaningful_lines
            file_counts['CSS (Styles & Mobile UI)'] += 1
        elif lang == 'JavaScript':
            stats['JavaScript (Client Architecture)'] += meaningful_lines
            file_counts['JavaScript (Client Architecture)'] += 1
        elif lang == 'SQL':
            stats['SQL (Database Schema & Seeds)'] += meaningful_lines
            file_counts['SQL (Database Schema & Seeds)'] += 1

print("="*60)
print("REAL MEANINGFUL CODE LINES (Excluding blanks, comments, json):")
print("="*60)
total_lines = 0
total_files = 0
for category, count in stats.items():
    fc = file_counts[category]
    total_lines += count
    total_files += fc
    print(f"{category:<35} | {fc:>4} files | {count:>7} lines")
print("="*60)
print(f"{'TOTAL MEANINGFUL SOURCE CODE':<35} | {total_files:>4} files | {total_lines:>7} lines")
print("="*60)
