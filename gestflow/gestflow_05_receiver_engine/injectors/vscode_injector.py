# ==========================================
# GESTFLOW VSCODE INJECTOR
# ==========================================
# Receives VSCode state from transfer packet
# Opens VSCode at exact file, line, column
# ==========================================
import sys
import os
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gestflow_05_receiver_engine.app_launcher import open_vscode

# Longest time we spend looking for the file on disk
SEARCH_TIME_LIMIT = 8   # seconds

# Folders that never hold the user's project files
_SKIP_DIRS = {
    'node_modules', '__pycache__', '.git', '.venv', 'venv', 'env',
    'site-packages', 'snap', 'AppData', 'Library', 'dist', 'build',
}


def _search_roots():
    """
    Where to look, most likely first.
    The home folder comes last; folders already searched are skipped there.
    """
    home = os.path.expanduser('~')
    roots = [os.path.join(home, d)
             for d in ('Documents', 'Desktop', 'Downloads')]
    roots.append(home)
    return [r for r in roots if os.path.isdir(r)]


def _find_file_locally(filename, project_name=None,
                       time_limit=SEARCH_TIME_LIMIT):
    """
    Searches this machine for a file by name.

    Returns (project_match, other_match):
      project_match → file inside a folder whose path contains the
                      project name (trustworthy)
      other_match   → first file with the same name anywhere else
                      (could be a different project — a guess)
    Either can be None. Stops after time_limit seconds.
    """
    print(f"🔍 Searching locally for: {filename}")
    if project_name:
        print(f"   In project: {project_name}")

    deadline    = time.time() + time_limit
    walked      = set()     # folders already searched
    other_match = None

    for root in _search_roots():
        for dirpath, dirnames, filenames in os.walk(root):

            if time.time() > deadline:
                print("⏱️  Search time limit reached")
                return None, other_match

            real = os.path.realpath(dirpath)
            if real in walked:
                dirnames[:] = []        # already searched via an earlier root
                continue
            walked.add(real)

            # Skip hidden folders and common noise
            dirnames[:] = [
                d for d in dirnames
                if not d.startswith('.') and d not in _SKIP_DIRS
            ]

            if filename in filenames:
                full_path = os.path.join(dirpath, filename)

                if project_name and project_name.lower() in dirpath.lower():
                    print(f"✅ Found in project: {full_path}")
                    return full_path, other_match

                if not other_match:
                    other_match = full_path
                    print(f"   Candidate (other folder): {full_path}")

    return None, other_match


def _open_embedded(filename, file_content, cursor_line,
                   file_path, git_branch):
    """Saves the sender's copy of the file and opens it."""
    temp_dir = os.path.join(os.path.expanduser('~'),
                            '.gestflow', 'received_files')
    try:
        os.makedirs(temp_dir, exist_ok=True)
        temp_path = os.path.join(temp_dir, filename)

        with open(temp_path, 'w', encoding='utf-8') as f:
            f.write(file_content)

        print(f"✅ File saved to: {temp_path}")
        print(f"   Opening VSCode at line {cursor_line}")

        success = open_vscode(temp_path, cursor_line)
        if success:
            print(f"\n💡 Note: This is a copy of the file from the sender.")
            print(f"   Original location: {file_path}")
            if git_branch:
                print(f"   From branch: {git_branch}")
        return success

    except Exception as e:
        print(f"⚠️  Could not save temp file: {e}")
        return False


def inject_vscode_state(state):
    """
    Opens VSCode at exact position.
    Order of attempts:
      1. File exists locally at the original path
      2. File found locally inside the same project folder
      3. The sender's embedded copy of the file
      4. A file with the same name in an unrelated folder (a guess)
      5. VSCode with no file
    A same-named file in another folder is only used when there is
    no embedded copy, so we never silently open the wrong project's file.
    """
    file_path      = state.get('filePath')
    cursor_line    = state.get('cursorLine') or 1
    git_branch     = state.get('gitBranch')
    project_name   = state.get('projectName')
    file_content   = state.get('fileContent')      # ← embedded content
    # Windows paths arrive on Linux with backslashes — split both kinds
    filename = (os.path.basename(file_path.replace('\\', '/'))
                if file_path else 'received_file.py')

    print(f"\n💻 VSCode State Injection:")
    print(f"   File    : {filename}")
    print(f"   Line    : {cursor_line}")
    print(f"   Branch  : {git_branch}")
    print(f"   Project : {project_name}")
    print(f"   Has embedded content: {'Yes' if file_content else 'No'}")

    if not file_path and not file_content:
        print("⚠️  No file path or content in state")
        return False

    # ── 1: File exists at original path ──
    if file_path:
        resolved = os.path.abspath(file_path)
        if os.path.exists(resolved):
            print(f"✅ Found at original path")
            return open_vscode(resolved, cursor_line)

    # ── 2: Search locally ──
    project_match, other_match = (None, None)
    if file_path:
        project_match, other_match = _find_file_locally(filename,
                                                        project_name)
    if project_match:
        return open_vscode(project_match, cursor_line)

    # ── 3: Sender's embedded copy ──
    if file_content:
        print(f"📥 Using embedded file content from sender")
        if _open_embedded(filename, file_content, cursor_line,
                          file_path, git_branch):
            return True

    # ── 4: Same filename, different folder (a guess) ──
    if other_match:
        print(f"⚠️  Not in project '{project_name}' — opening a file with "
              f"the same name instead: {other_match}")
        return open_vscode(other_match, cursor_line)

    # ── 5: Nothing worked ──
    print(f"\n⚠️  Could not find or receive file")
    print(f"   Opening VSCode without file")
    return open_vscode()


# ── Test block ──
if __name__ == "__main__":
    print("💻 VSCode Cross-Platform Injector Test")
    print("=" * 40)

    test_state = {
        'filePath'   : '/home/stephen/gestflow/gestflow-learning/gestflow/gestflow_02_content_engine/main.py',
        'cursorLine' : 296,
        'gitBranch'  : 'main',
        'projectName': 'gestflow-learning'
    }

    inject_vscode_state(test_state)