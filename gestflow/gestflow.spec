# ==========================================
# gestflow.spec
# PyInstaller build configuration
# ==========================================
import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

REPO_ROOT = os.path.abspath('.')
GESTFLOW_DIR = REPO_ROOT

# ── Data files MediaPipe/TensorFlow need but PyInstaller won't find on its own ──
datas = []
datas += collect_data_files('mediapipe')
datas += collect_data_files('tensorflow', include_py_files=False)

# ── GestFlow's own non-python assets (model, gesture map, extensions) ──
datas += [
    (os.path.join(GESTFLOW_DIR, 'gestflow_01_gesture_engine', 'gesture_classifier.tflite'),
     'gestflow_01_gesture_engine'),
    (os.path.join(GESTFLOW_DIR, 'gestflow_01_gesture_engine', 'hand_landmarker.task'),
     'gestflow_01_gesture_engine'),
    (os.path.join(GESTFLOW_DIR, 'gestflow_01_gesture_engine', 'gesture_map.json'),
     'gestflow_01_gesture_engine'),
    (os.path.join(GESTFLOW_DIR, 'gestflow_03_browser_extension'),
     'gestflow_03_browser_extension'),
    (os.path.join(GESTFLOW_DIR, 'gestflow_03_vscode_extension'),
     'gestflow_03_vscode_extension'),
    (os.path.join(GESTFLOW_DIR, 'gestflow_02_content_engine', 'app_mapping.json'),
     'gestflow_02_content_engine'),
]

# ── Hidden imports — modules PyInstaller's static scan is likely to miss ──
hiddenimports = []
hiddenimports += collect_submodules('mediapipe')
hiddenimports += collect_submodules('gestflow_08_installer_engine')
hiddenimports += [
    'cv2',
    'tensorflow',
    'tensorflow.lite',
    'google.protobuf',
    'websockets',
    'websockets.legacy',
    'zeroconf',
    'zeroconf._utils.ipaddress',
    'plyer.platforms.linux.notification',
    'plyer.platforms.win.notification',
    'plyer.platforms.macosx.notification',
]

a = Analysis(
    ['launcher.py'],
    pathex=[GESTFLOW_DIR],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='GestFlow',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,   # keep terminal visible for now — flip to False once GUI wrapper exists
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='GestFlow',
)