# ==========================================
# GESTFLOW LAUNCHER — entry point for the
# frozen binary (PyInstaller target)
# ==========================================
import os
import sys

# Ensure the frozen bundle's internal paths resolve correctly
if getattr(sys, 'frozen', False):
    BUNDLE_DIR = sys._MEIPASS
else:
    BUNDLE_DIR = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, BUNDLE_DIR)

from gestflow_08_installer_engine.engine import run_full_install, InstallerLogger
from gestflow_08_installer_engine.logger import cli_listener
from gestflow_08_installer_engine.paths import GESTFLOW_DIR

MARKER_FILE = os.path.join(GESTFLOW_DIR, '.installed')


def needs_install() -> bool:
    return not os.path.exists(MARKER_FILE)


def mark_installed():
    os.makedirs(GESTFLOW_DIR, exist_ok=True)
    with open(MARKER_FILE, 'w') as f:
        f.write('1')


def main():
    if needs_install():
        print("🤚 First run — installing GestFlow...")
        log = InstallerLogger()
        log.attach(cli_listener)
        result = run_full_install(log)

        if not result.success:
            print("\n⚠️  Installation finished with warnings.")
            print("   GestFlow may still work — starting anyway.\n")

        mark_installed()

    # Hand off to the real app
    from gestflow_02_content_engine import main as gestflow_main
    gestflow_main.run()


if __name__ == '__main__':
    main()