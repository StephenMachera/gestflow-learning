# ==========================================
# GESTFLOW INSTALLER ENGINE — engine.py
# ==========================================
# This is the ONLY module the GUI and CLI import.
# Nothing outside this package should reach into
# dependencies.py / chrome_extension.py etc directly.
# ==========================================

from .logger import InstallerLogger
from .paths import ensure_gestflow_dirs
from .dependencies import install_dependencies
from .chrome_extension import install_chrome_extension, manual_instructions as chrome_manual
from .vscode_extension import install_vscode_extension, manual_instructions as vscode_manual
from .system_check import verify_installation

VERSION = "1.0.0"


class InstallResult:
    def __init__(self):
        self.dependencies_ok = False
        self.chrome_ok = False
        self.vscode_ok = False
        self.report = {}
        self.chrome_manual_steps = []
        self.vscode_manual_steps = []

    @property
    def success(self) -> bool:
        return self.dependencies_ok and all(self.report.values())


def run_full_install(log: InstallerLogger = None) -> InstallResult:
    """
    The single function that does everything setup.py used to do —
    but now callable from a GUI, a CLI, or a test, with the same
    guarantees and the same structured result.
    """
    log = log or InstallerLogger()
    result = InstallResult()

    import sys

    log.step(1, 5, "Installing Python dependencies")
    if getattr(sys, 'frozen', False):
        log.ok("Dependencies bundled — skipping")
        result.dependencies_ok = True
    else:
        result.dependencies_ok = install_dependencies(log)

    log.step(2, 5, "Creating GestFlow config folder")
    for folder in ensure_gestflow_dirs():
        log.ok(f"Created: {folder}")

    log.step(3, 5, "Installing Chrome/Brave extension")
    result.chrome_ok = install_chrome_extension(log)
    if not result.chrome_ok:
        result.chrome_manual_steps = chrome_manual()

    log.step(4, 5, "Installing VSCode extension")
    result.vscode_ok = install_vscode_extension(log)
    if not result.vscode_ok:
        result.vscode_manual_steps = vscode_manual()

    log.step(5, 5, "Verifying installation")
    result.report = verify_installation(log)

    return result


def get_version() -> str:
    return VERSION