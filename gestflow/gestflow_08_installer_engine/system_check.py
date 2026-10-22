# ==========================================
# GESTFLOW INSTALLER ENGINE — system_check.py
# ==========================================
import subprocess
from .logger import InstallerLogger
from .paths import GESTFLOW_DIR
import os


def verify_installation(log: InstallerLogger) -> dict:
    """Returns a structured report — used by both CLI and GUI (and `gestflow doctor`)."""
    report = {}

    packages = ['mediapipe', 'cv2', 'tensorflow', 'numpy', 'websockets', 'zeroconf']
    for pkg in packages:
        try:
            __import__(pkg)
            log.ok(f"Package: {pkg}")
            report[pkg] = True
        except ImportError:
            log.fail(f"Missing: {pkg}")
            report[pkg] = False

    report['camera'] = _check_camera(log)
    report['vscode_cli'] = _check_vscode_cli(log)
    report['config_folder'] = os.path.exists(GESTFLOW_DIR)
    if report['config_folder']:
        log.ok(f"Config folder: {GESTFLOW_DIR}")
    else:
        log.warn("Config folder: missing")

    return report


def _check_camera(log) -> bool:
    try:
        import cv2
        for index in (0, 1, 2):
            cap = cv2.VideoCapture(index)
            if cap.isOpened():
                log.ok(f"Camera: found at index {index}")
                cap.release()
                return True
        log.warn("Camera: not detected")
        return False
    except Exception:
        log.warn("Camera: check failed")
        return False


def _check_vscode_cli(log) -> bool:
    for cmd in ('code', 'code-insiders'):
        try:
            result = subprocess.run([cmd, '--version'], capture_output=True)
            if result.returncode == 0:
                log.ok(f"VSCode CLI: {cmd}")
                return True
        except FileNotFoundError:
            continue
    log.warn("VSCode CLI: not in PATH")
    return False