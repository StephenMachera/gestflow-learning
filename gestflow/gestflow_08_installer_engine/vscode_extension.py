# ==========================================
# GESTFLOW INSTALLER ENGINE — vscode_extension.py
# ==========================================
import os
import shutil
import subprocess
from .paths import VSCODE_EXT_SRC, VSCODE_EXTENSIONS_DIR
from .logger import InstallerLogger


def install_vscode_extension(log: InstallerLogger) -> bool:
    if not os.path.exists(VSCODE_EXT_SRC):
        log.warn(f"VSCode extension not found: {VSCODE_EXT_SRC}")
        return False

    dist_path = os.path.join(VSCODE_EXT_SRC, 'dist', 'extension.js')
    if not os.path.exists(dist_path):
        log.info("Bundle not found — building now...")
        if not _bundle(log):
            return False

    if not os.path.exists(VSCODE_EXTENSIONS_DIR):
        log.warn(f"VSCode extensions folder not found: {VSCODE_EXTENSIONS_DIR}")
        return False

    dest = os.path.join(VSCODE_EXTENSIONS_DIR, 'gestflow-vscode-1.0.0')
    try:
        if os.path.exists(dest):
            shutil.rmtree(dest)
        shutil.copytree(
            VSCODE_EXT_SRC, dest,
            ignore=shutil.ignore_patterns('node_modules', '.git', '*.pem')
        )
        log.ok(f"VSCode extension installed: {dest}")
        return True
    except Exception as e:
        log.warn(f"Copy failed: {e}")
        return False


def _bundle(log: InstallerLogger) -> bool:
    result = subprocess.run(
        ['npx', 'esbuild', 'extension.js', '--bundle',
         '--platform=node', '--outfile=dist/extension.js',
         '--external:vscode'],
        cwd=VSCODE_EXT_SRC, capture_output=True, text=True
    )
    if result.returncode == 0:
        log.ok("Extension bundled successfully")
        return True
    log.warn(f"Bundle failed: {result.stderr[:200]}")
    return False


def manual_instructions() -> list[str]:
    return [
        "Open VSCode",
        "Press Ctrl+Shift+P",
        "Type: Extensions: Install from VSIX",
        "Select gestflow-vscode.vsix from the installer folder",
    ]