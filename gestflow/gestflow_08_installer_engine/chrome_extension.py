# ==========================================
# GESTFLOW INSTALLER ENGINE — chrome_extension.py
# ==========================================
import os
import json
import shutil
import tempfile
import subprocess
from .paths import OS_NAME, EXTENSION_ID, UPDATE_URL, CHROME_EXT_SRC
from .logger import InstallerLogger


def _policy_dict():
    return {"ExtensionInstallForcelist": [f"{EXTENSION_ID};{UPDATE_URL}"]}


def install_chrome_extension(log: InstallerLogger) -> bool:
    policy = _policy_dict()

    if OS_NAME == 'Linux':
        return _linux(policy, log)
    elif OS_NAME == 'Windows':
        return _windows(policy, log)
    elif OS_NAME == 'Darwin':
        return _mac(policy, log)

    log.warn(f"Unsupported OS for extension policy: {OS_NAME}")
    return False


def _linux(policy, log) -> bool:
    dirs = [
        '/etc/opt/chrome/policies/managed',
        '/etc/chromium/policies/managed',
        '/etc/brave/policies/managed',
        '/etc/opt/edge/policies/managed',
    ]
    tmp = tempfile.mktemp(suffix='.json')
    with open(tmp, 'w') as f:
        json.dump(policy, f, indent=2)

    any_ok = False
    for d in dirs:
        target = os.path.join(d, 'gestflow.json')
        try:
            os.makedirs(d, exist_ok=True)
            shutil.copy(tmp, target)
            log.ok(f"Policy written: {target}")
            any_ok = True
            continue
        except PermissionError:
            pass

        ok1 = subprocess.run(['sudo', 'mkdir', '-p', d],
                              capture_output=True).returncode == 0
        ok2 = subprocess.run(['sudo', 'cp', tmp, target],
                              capture_output=True).returncode == 0
        if ok1 and ok2:
            log.ok(f"Policy written (sudo): {target}")
            any_ok = True
        else:
            log.warn(f"Could not write: {target}")

    return any_ok


def _windows(policy, log) -> bool:
    try:
        import winreg
        entry = policy["ExtensionInstallForcelist"][0]
        keys = [
            r'SOFTWARE\Policies\Google\Chrome\ExtensionInstallForcelist',
            r'SOFTWARE\Policies\BraveSoftware\Brave\ExtensionInstallForcelist',
            r'SOFTWARE\Policies\Microsoft\Edge\ExtensionInstallForcelist',
        ]
        any_ok = False
        for key_path in keys:
            try:
                key = winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE,
                                          key_path, 0, winreg.KEY_WRITE)
                winreg.SetValueEx(key, '1', 0, winreg.REG_SZ, entry)
                winreg.CloseKey(key)
                log.ok(f"Registry written: {key_path}")
                any_ok = True
            except Exception as e:
                log.warn(f"Registry skipped: {key_path} ({e})")
        return any_ok
    except ImportError:
        log.warn("winreg unavailable")
        return False


def _mac(policy, log) -> bool:
    files = [
        '/Library/Managed Preferences/com.google.Chrome.json',
        '/Library/Managed Preferences/com.brave.Browser.json',
    ]
    tmp = tempfile.mktemp(suffix='.json')
    with open(tmp, 'w') as f:
        json.dump(policy, f, indent=2)

    any_ok = False
    for target in files:
        d = os.path.dirname(target)
        ok1 = subprocess.run(['sudo', 'mkdir', '-p', d],
                              capture_output=True).returncode == 0
        ok2 = subprocess.run(['sudo', 'cp', tmp, target],
                              capture_output=True).returncode == 0
        if ok1 and ok2:
            log.ok(f"Policy written: {target}")
            any_ok = True
        else:
            log.warn(f"Could not write: {target}")
    return any_ok


def manual_instructions() -> list[str]:
    """Returned to caller — GUI can show this in a dialog, CLI prints it."""
    return [
        "Open Chrome or Brave",
        "Go to: chrome://extensions/",
        "Enable Developer Mode (top right)",
        "Click 'Load unpacked'",
        f"Select this folder: {CHROME_EXT_SRC}",
    ]