# ==========================================
# GESTFLOW INSTALLER ENGINE — paths.py
# ==========================================
# Single responsibility:
#   → Resolve every path the installer needs
#   → No other module computes a path itself
# ==========================================

import os
import platform

OS_NAME  = platform.system()
HOME_DIR = os.path.expanduser('~')

# ── This file lives at: gestflow/gestflow_08_installer_engine/paths.py ──
ENGINE_DIR    = os.path.dirname(os.path.abspath(__file__))
GESTFLOW_ROOT = os.path.dirname(ENGINE_DIR)   # .../gestflow/

# ── Source folders (inside the repo) ──
CHROME_EXT_SRC = os.path.join(GESTFLOW_ROOT, 'gestflow_03_browser_extension')
VSCODE_EXT_SRC = os.path.join(GESTFLOW_ROOT, 'gestflow_03_vscode_extension')
REQUIREMENTS   = os.path.join(os.path.dirname(GESTFLOW_ROOT), 'requirements.txt')

# ── GestFlow user config (created on install) ──
GESTFLOW_DIR   = os.path.join(HOME_DIR, '.gestflow')
RECEIVED_DIR   = os.path.join(GESTFLOW_DIR, 'received_files')
LOGS_DIR       = os.path.join(GESTFLOW_DIR, 'logs')
EXTENSION_DIR  = os.path.join(GESTFLOW_DIR, 'extension')

# ── Chrome extension identity (never regenerate without the .pem!) ──
EXTENSION_ID = 'jhbbfpooppojigjokcbloggljambampo'
UPDATE_URL   = 'https://StephenMachera.github.io/gestflow-learning/extension/update.xml'

# ── VSCode extensions folder per OS (same relative path everywhere) ──
VSCODE_EXTENSIONS_DIR = os.path.join(HOME_DIR, '.vscode', 'extensions')


def ensure_gestflow_dirs():
    """Creates every GestFlow config folder. Idempotent — safe to call anytime."""
    for folder in (GESTFLOW_DIR, RECEIVED_DIR, LOGS_DIR, EXTENSION_DIR):
        os.makedirs(folder, exist_ok=True)
    return [GESTFLOW_DIR, RECEIVED_DIR, LOGS_DIR, EXTENSION_DIR]