# ==========================================
# GESTFLOW APP LAUNCHER
# ==========================================
# Single responsibility:
#   → Open the correct app for each content type
#   → Cross platform (Linux, Windows, Mac)
# ==========================================

import platform
import subprocess
import os
import sys
import shutil

def get_os():
    """Returns current OS name."""
    system = platform.system()
    return{
        'Linux':'linux',
        'Windows':'windows',
        'Darwin':'darwin'
    }.get(system, 'linux')

OS = get_os()


# ══════════════════════════════════════════
# CHILD PROCESS ENVIRONMENT
# ══════════════════════════════════════════

def _clean_env():
    """
    Environment for programs GestFlow starts (browser, VSCode, VLC...).

    A frozen (PyInstaller) app points LD_LIBRARY_PATH at its own bundled
    libraries. Programs we start must NOT load those, or they can crash
    on start. PyInstaller keeps the original value in *_ORIG.
    """
    env = os.environ.copy()
    if getattr(sys, 'frozen', False):
        for var in ('LD_LIBRARY_PATH', 'DYLD_LIBRARY_PATH'):
            original = env.get(var + '_ORIG')
            if original is not None:
                env[var] = original
            else:
                env.pop(var, None)
    return env


def _spawn(cmd):
    """Starts a program detached, with a clean environment."""
    kwargs = {
        'env'   : _clean_env(),
        'stdout': subprocess.DEVNULL,
        'stderr': subprocess.DEVNULL,
    }
    if OS != 'windows':
        kwargs['start_new_session'] = True
    return subprocess.Popen(cmd, **kwargs)


# ══════════════════════════════════════════
# BROWSERS
# ══════════════════════════════════════════

# family → how to find it on each OS
_BROWSERS = {
    'chrome'  : {'linux'  : ['google-chrome', 'google-chrome-stable'],
                 'windows': [r'Google\Chrome\Application\chrome.exe'],
                 'darwin' : 'Google Chrome'},
    'chromium': {'linux'  : ['chromium', 'chromium-browser'],
                 'windows': [],
                 'darwin' : 'Chromium'},
    'brave'   : {'linux'  : ['brave-browser'],
                 'windows': [r'BraveSoftware\Brave-Browser\Application\brave.exe'],
                 'darwin' : 'Brave Browser'},
    'edge'    : {'linux'  : ['microsoft-edge', 'microsoft-edge-stable'],
                 'windows': [r'Microsoft\Edge\Application\msedge.exe'],
                 'darwin' : 'Microsoft Edge'},
}

# Order tried when the sender's browser is unknown or not installed
_BROWSER_ORDER = ['chrome', 'chromium', 'brave', 'edge']

# Names that may arrive from the sender → family
_ALIASES = {
    'google-chrome'  : 'chrome',
    'chrome'         : 'chrome',
    'chromium'       : 'chromium',
    'brave-browser'  : 'brave',
    'brave'          : 'brave',
    'microsoft-edge' : 'edge',
    'edge'           : 'edge',
}


def _find_browser(family):
    """
    Returns the command prefix that starts this browser,
    or None if it is not installed.
    """
    spec = _BROWSERS[family]

    if OS == 'linux':
        for exe in spec['linux']:
            path = shutil.which(exe)
            if path:
                return [path]

    elif OS == 'windows':
        bases = [os.environ.get(v, '')
                 for v in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA')]
        for rel in spec['windows']:
            for base in bases:
                if base:
                    path = os.path.join(base, rel)
                    if os.path.exists(path):
                        return [path]

    elif OS == 'darwin':
        app = spec['darwin']
        try:
            check = subprocess.run(['open', '-Ra', app],
                                   capture_output=True, env=_clean_env())
            if check.returncode == 0:
                return ['open', '-a', app]
        except Exception:
            pass

    return None


def _open_default_browser(url):
    """Last resort — the system default browser."""
    try:
        if OS == 'linux':
            _spawn(['xdg-open', url])
        else:
            import webbrowser
            webbrowser.open(url)
        print(f"✅ Opened in the default browser: {url}")
        return True
    except Exception as e:
        print(f"⚠️  Could not open browser: {e}")
        return False


def open_browser(url, preferred=None):
    """
    Opens a URL in a Chrome-family browser.

    preferred → the sender's browser if known ('chrome', 'brave'...).
    Order: preferred, then Chrome, Chromium, Brave, Edge,
    then the system default as a last resort.
    """
    if not url:
        print("⚠️  No URL provided")
        return False

    order = list(_BROWSER_ORDER)
    family = _ALIASES.get((preferred or '').lower())
    if family:
        order.remove(family)
        order.insert(0, family)

    for family in order:
        cmd = _find_browser(family)
        if not cmd:
            continue
        try:
            _spawn(cmd + [url])
            print(f"✅ Browser opened ({family}): {url}")
            return True
        except Exception as e:
            print(f"⚠️  {family} failed to start: {e}")

    return _open_default_browser(url)


# ══════════════════════════════════════════
# OTHER APP LAUNCHERS
# ══════════════════════════════════════════

def open_vscode(file_path=None, line=None):
    """
    Opens VSCode at specific file and line.
    Cross-platform — handles Windows PATH issues.
    """
    os_name = platform.system()

    # ── Find VSCode executable ──
    vscode_commands = ['code']

    if os_name == 'Windows':
        # Common Windows VSCode locations
        possible_paths = [
            os.path.join(os.environ.get('LOCALAPPDATA', ''),
                        'Programs', 'Microsoft VS Code', 'bin', 'code.cmd'),
            os.path.join(os.environ.get('PROGRAMFILES', ''),
                        'Microsoft VS Code', 'bin', 'code.cmd'),
            'code.cmd',
            'code',
        ]
        vscode_commands = possible_paths

    # Try each command until one works
    for cmd in vscode_commands:
        try:
            args = [cmd, '--reuse-window']

            if file_path and line:
                args += ['--goto', f"{file_path}:{line}"]
            elif file_path:
                args += [file_path]

            _spawn(args)
            print(f"✅ VSCode opened via: {cmd}")
            return True

        except FileNotFoundError:
            continue
        except Exception as e:
            print(f"⚠️  {cmd} failed: {e}")
            continue

    print("⚠️  VSCode not found — trying to open via system default...")

    # Last resort — open with system default
    try:
        if os_name == 'Windows':
            os.startfile(file_path or '.')
        elif os_name == 'Darwin':
            _spawn(['open', '-a', 'Visual Studio Code', file_path or '.'])
        else:
            _spawn(['xdg-open', file_path or '.'])
        return True
    except Exception as e:
        print(f"⚠️  Could not open VSCode: {e}")
        return False


def open_vlc(file_path=None, timestamp=0):
    """Opens VLC — cross platform."""
    from gestflow_05_receiver_engine.injectors.vlc_injector import (
        _find_vlc_executable,
        _open_vlc
    )

    vlc_exe = _find_vlc_executable()
    if not vlc_exe:
        print("❌ VLC not found")
        return False

    if file_path:
        return _open_vlc(vlc_exe, file_path, timestamp, 100)

    try:
        _spawn([vlc_exe])
        return True
    except Exception as e:
        print(f"⚠️  Could not open VLC: {e}")
        return False


def open_file_manager(path=None):
    """
    Opens file manager at a specific path.
    """
    target = path or os.path.expanduser('~')
    try:
        if OS == 'windows':
            cmd = ['explorer', target]
        elif OS == 'darwin':
            cmd = ['open', target]
        else:
            cmd = ['xdg-open', target]
        _spawn(cmd)
        print(f"✅ File manager opened: {target}")
        return True

    except Exception as e:
        print(f"⚠️  Could not open file manager: {e}")
        return False


def get_launcher(content_type):
    """
    Returns the correct launcher function for a content type.
    Used by receiver.py to open the right app.
    """
    launchers = {
        'code'   : open_vscode,
        'browser': open_browser,
        'video'  : open_vlc,
        'audio'  : open_vlc,
        'file'   : open_file_manager,
    }
    return launchers.get(content_type)

# ── Test block ──
if __name__ == "__main__":
    print("🚀 GestFlow App Launcher Test")
    print("=" * 40)
    print(f"OS: {OS}\n")

    print("Testing browser launcher...")
    open_browser("https://github.com/StephenMachera/gestflow")

    print("\nTesting VSCode launcher...")
    open_vscode("/home/user/test.py", line=42)