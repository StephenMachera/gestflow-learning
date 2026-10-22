# ==========================================
# GESTFLOW INSTALLER ENGINE — dependencies.py
# ==========================================
import sys
import subprocess
from .paths import REQUIREMENTS
from .logger import InstallerLogger


def install_dependencies(log: InstallerLogger) -> bool:
    """Installs all Python packages from requirements.txt."""
    log.info(f"Installing from {REQUIREMENTS}")

    try:
        result = subprocess.run(
            [sys.executable, '-m', 'pip', 'install',
             '-r', REQUIREMENTS, '--quiet'],
            capture_output=True, text=True
        )
    except Exception as e:
        log.fail(f"Could not run pip: {e}")
        return False

    if result.returncode == 0:
        log.ok("All Python dependencies installed")
        return True
    else:
        log.warn(f"Some packages failed: {result.stderr[-300:]}")
        return False