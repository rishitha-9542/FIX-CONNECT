import os

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

INCLUDE_DIRS = ['backend', 'ai_ml', 'database', 'frontend', 'tests', 'scripts']
VALID_EXTENSIONS = {'.py', '.js', '.html', '.css', '.sql', '.json'}
EXCLUDE_DIRS = {'node_modules', '.git', '__pycache__', '.pytest_cache', 'venv', '.venv', 'dist', 'build'}

def count_lines():
    stats = {}
    total_lines = 0
    total_files = 0

    for dir_name in INCLUDE_DIRS:
        dir_path = os.path.join(PROJECT_ROOT, dir_name)
        if not os.path.exists(dir_path):
            continue
        dir_lines = 0
        dir_files = 0
        
        for root, dirs, files in os.walk(dir_path):
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                if ext in VALID_EXTENSIONS:
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            lines = len(f.readlines())
                            dir_lines += lines
                            dir_files += 1
                    except Exception as e:
                        pass
        stats[dir_name] = {'lines': dir_lines, 'files': dir_files}
        total_lines += dir_lines
        total_files += dir_files

    print("=" * 50)
    print(f"{'DIRECTORY':<20} | {'FILES':<10} | {'LINES':<10}")
    print("-" * 50)
    for d, s in stats.items():
        print(f"{d:<20} | {s['files']:<10} | {s['lines']:<10}")
    print("=" * 50)
    print(f"{'TOTAL':<20} | {total_files:<10} | {total_lines:<10}")
    print("=" * 50)
    return total_lines

if __name__ == '__main__':
    count_lines()
