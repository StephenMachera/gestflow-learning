# ==========================================
# GESTFLOW — MAIN ENTRY POINT
# Full pipeline: Phase 1 → 2 → 3 → 4
# ==========================================
import time
import json
import sys
import os
import threading

# ── Path setup ──
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(BASE_DIR)
PROJECT_ROOT = os.path.dirname(PARENT_DIR)

for path in (BASE_DIR, PARENT_DIR, PROJECT_ROOT):
    if path not in sys.path:
        sys.path.append(path)


def ensure_project_python():
    """
    Use the project's virtual environment when available.
    Skipped entirely inside a frozen (PyInstaller) binary —
    there is no venv to switch to, sys.executable IS the app.
    """
    if getattr(sys, 'frozen', False):
        return

    venv_python = os.path.join(PROJECT_ROOT, "gestflow-env", "bin", "python")
    if not os.path.exists(venv_python) or sys.executable == venv_python:
        return

    try:
        import websockets  # noqa: F401
    except ModuleNotFoundError:
        print(f"🔧 Switching to project Python: {venv_python}")
        os.execv(venv_python, [venv_python, __file__, *sys.argv[1:]])


ensure_project_python()

# ── Phase 1 import ──
from gestflow_06_integration.gesture_engine import (
    start_gesture_engine,
    register_action
)

# ── Phase 2 imports (package-qualified — required for PyInstaller) ──
from gestflow_02_content_engine.browser_bridge_server import (
    start_bridge_server,
    is_extension_connected,
    get_connected_browsers
)
from gestflow_02_content_engine.content_classifier import classify_content
from gestflow_02_content_engine.screen_reader import get_active_content

# ── Phase 3 imports ──
from gestflow_03_state_capture.packet_builder import (
    build_transfer_packet,
    serialize_packet
)
from gestflow_03_state_capture.packet_validator import validate_packet
from gestflow_03_state_capture.device_info import get_device_info

# ── Phase 4 imports ──
from gestflow_04_transfer_protocal.peer_manager import (
    start_peer_cleanup,
    get_target_peer,
    get_online_peer_count,
    print_peer_list,
    get_all_peers,
    get_online_peers,
    update_peer_last_seen,
    mark_peer_offline,
)
from gestflow_04_transfer_protocal.discovery import (
    start_discovery,
    stop_discovery,
    is_discovery_active
)
from gestflow_04_transfer_protocal.transfer_server import (
    start_transfer_server,
    register_packet_handler
)
from gestflow_04_transfer_protocal.transfer_client import (
    send_packet,
    ping_peer,
    request_offer
)
# ── Offer state (sender side of the grab → catch flow) ──
from gestflow_04_transfer_protocal.offer_manager import (
    create_offer,
    cancel_offer,
    get_active_offer,
    set_consumed_callback
)

from gestflow_05_receiver_engine.receiver import handle_received_packet


# ══════════════════════════════════════════
# GESTURE ACTION HANDLERS
# ══════════════════════════════════════════

_grabbed_content = None
_grabbed_packet  = None


def on_grab_gesture(gesture_info):
    """FIST gesture — grab content and hold it."""
    import gestflow_06_integration.gesture_engine as ge

    print("\n✊ GRAB gesture — detecting content...")

    raw_window = get_active_content()
    if not raw_window:
        print("❌ Could not detect active window")
        ge._grab_status = "❌ Could not detect content"
        return

    classified = classify_content(raw_window)
    if not classified:
        print("❌ Could not classify content")
        ge._grab_status = "❌ Could not classify content"
        return

    packet = build_transfer_packet(
        classified_content=classified,
        gesture='GRAB_CONTENT'
    )

    if not packet:
        ge._grab_status = "❌ Could not build packet"
        return

    validation = validate_packet(packet)
    if not validation['valid']:
        print(f"❌ Invalid packet: {validation['message']}")
        ge._grab_status = "❌ Invalid packet"
        return

    ge._grabbed_content = classified
    ge._grabbed_packet  = packet

    # This machine is now the sender: open an offer that expires on its own
    offer_id = create_offer(packet)

    content_type = classified.get('contentType', 'unknown')
    app          = classified.get('app', 'unknown')

    print(f"\n✅ Content grabbed!")
    print(f"   App     : {app}")
    print(f"   Type    : {content_type}")
    print(f"   Offer   : {offer_id} (open for 30 seconds)")
    print(f"   Show an open palm to the other machine, or THROW to send")

    ge._grab_status = f"✊ {content_type} grabbed — throw it! 👉"


def on_throw_right(gesture_info):
    """THROW RIGHT — send grabbed content to peer."""
    import gestflow_06_integration.gesture_engine as ge

    all_peers    = get_all_peers()
    online_peers = get_online_peers()
    print(f"\n🔍 DEBUG:")
    print(f"   All peers    : {len(all_peers)}")
    print(f"   Online peers : {len(online_peers)}")
    for p in all_peers:
        print(f"   → {p.get('name')} ({p.get('ip')}) online={p.get('online')}")

    if not ge._grabbed_packet:
        print("⚠️  Nothing grabbed — make FIST gesture first")
        ge._grab_status = "⚠️  Nothing grabbed — make FIST first ✊"
        return

    print("\n👉 THROW RIGHT — sending to target device...")
    target = get_target_peer()

    if not target:
        print("⚠️  No peers online")
        ge._grab_status = "⚠️  No peers found on network"
        return

    ge._grab_status = f"👉 Throwing to {target['name']}..."

    result = send_packet(ge._grabbed_packet, target)

    if result.get('status') == 'DELIVERED':
        print(f"✅ Delivered to {target['name']}")
        cancel_offer()
        ge._grabbed_packet  = None
        ge._grabbed_content = None
        ge._grab_status     = f"✅ Delivered to {target['name']}!"
    else:
        print(f"❌ Transfer failed")
        ge._grab_status = f"❌ Transfer failed — try again"


def on_throw_left(gesture_info):
    on_throw_right(gesture_info)


def on_pinch_gesture(gesture_info):
    on_grab_gesture(gesture_info)


def on_cancel_gesture(gesture_info):
    import gestflow_06_integration.gesture_engine as ge

    print("\n🤙 CANCEL — clearing grabbed content")
    cancel_offer()
    ge._grabbed_content = None
    ge._grabbed_packet  = None
    ge._grab_status     = None
    print("✅ Transfer cancelled")


def on_release_gesture(gesture_info):
    """OPEN PALM — catch an offer another machine has open."""
    import gestflow_06_integration.gesture_engine as ge

    # A machine that is offering ignores its own palm
    if get_active_offer():
        print("\n🖐️  Palm ignored — this machine has its own offer open")
        return

    peers = get_online_peers()
    if not peers:
        print("\n🖐️  No other GestFlow machines online")
        ge._grab_status = "⚠️  No other machines found"
        return

    print(f"\n🖐️  CATCH — asking {len(peers)} machine(s) for an offer...")
    me = get_device_info()
    my_info = {'name': me['name'], 'ip': me['ip']}

    for peer in peers:
        packet = request_offer(peer, my_info)
        if not packet:
            continue

        validation = validate_packet(packet)
        if not validation['valid']:
            print(f"❌ Invalid packet: {validation['message']}")
            continue

        print(f"✅ Caught from {peer.get('name')}")
        handle_received_packet(packet)
        return

    print("ℹ️  Nothing to catch right now")


def _clear_grab_after_catch():
    """Runs on the sender when another machine catches its offer."""
    import gestflow_06_integration.gesture_engine as ge
    ge._grabbed_content = None
    ge._grabbed_packet  = None
    ge._grab_status     = "✅ Caught by another machine"


def on_expand_gesture(gesture_info):
    print("\n🖖 EXPAND gesture detected — coming in v2")


def on_select_multiple(gesture_info):
    print("\n✌️  SELECT MULTIPLE detected — coming in v2")


# ══════════════════════════════════════════
# SERVICES STARTUP
# ══════════════════════════════════════════

def keep_peers_alive():
    def ping_one(peer):
        import socket
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((peer['ip'], peer['port']))
            sock.close()
            if result == 0:
                update_peer_last_seen(peer['id'])
                return True
            mark_peer_offline(peer['id'])
            return False
        except Exception:
            mark_peer_offline(peer['id'])
            return False

    def run_loop():
        while True:
            time.sleep(15)
            for peer in get_all_peers():
                ping_one(peer)

    thread = threading.Thread(target=run_loop, daemon=True)
    thread.start()


def start_services():
    print("🤚 GestFlow Starting...")
    print("=" * 40)

    device = get_device_info()
    print(f"\n🖥️  This device  : {device['name']}")
    print(f"   IP address  : {device['ip']}")
    print(f"   OS          : {device['os']}")
    print(f"   P2P port    : {device['port']}")

    print(f"\n📡 Starting browser bridge...")
    start_bridge_server()
    print(f"✅ Browser bridge ready")

    print(f"\n🧹 Starting peer cleanup...")
    start_peer_cleanup()
    print(f"✅ Peer cleanup ready")

    print(f"\n🖧  Starting transfer server...")
    register_packet_handler(handle_received_packet)
    start_transfer_server()
    print(f"✅ Transfer server ready")

    print(f"\n📡 Starting discovery...")
    start_discovery()
    print(f"✅ Discovery ready")

    keep_peers_alive()

    print(f"\n✋ Registering gesture actions...")
    register_action('GRAB_CONTENT'   , on_grab_gesture)
    register_action('THROW_RIGHT'    , on_throw_right)
    register_action('THROW_LEFT'     , on_throw_left)
    register_action('GRAB_SMALL'     , on_pinch_gesture)
    register_action('CANCEL_TRANSFER', on_cancel_gesture)
    register_action('RELEASE_CONTENT', on_release_gesture)
    set_consumed_callback(_clear_grab_after_catch)
    # The classifier often reads an open palm as EXPAND, so both catch
    register_action('EXPAND_CONTENT' , on_release_gesture)
    register_action('SELECT_MULTIPLE', on_select_multiple)
    print(f"✅ Gesture actions registered")

    print(f"\n{'=' * 40}")
    print(f"✅ All services running")
    print(f"{'=' * 40}\n")


def wait_for_extension(timeout=10):
    print("⏳ Waiting for browser extension...")
    for i in range(timeout * 2):
        if is_extension_connected():
            browsers = get_connected_browsers()
            print(f"🌐 Browser extension connected ✅ {browsers}\n")
            return True
        time.sleep(0.5)
    print("🌐 Extension not connected — fallback active\n")
    return False


def keep_extension_alive():
    from gestflow_02_content_engine.browser_bridge_server import _loop
    import asyncio

    async def ping_all():
        from gestflow_02_content_engine.browser_bridge_server import _connected_browsers
        for ws in list(_connected_browsers.keys()):
            try:
                await ws.send(json.dumps({'type': 'PING'}))
            except Exception:
                pass

    def run_loop():
        while True:
            time.sleep(20)
            if _loop and is_extension_connected():
                asyncio.run_coroutine_threadsafe(ping_all(), _loop)

    thread = threading.Thread(target=run_loop, daemon=True)
    thread.start()


# ══════════════════════════════════════════
# ENTRY POINT — callable by launcher.py / PyInstaller
# ══════════════════════════════════════════

def run():
    start_services()
    wait_for_extension(timeout=10)
    keep_extension_alive()

    print(f"👥 Online peers: {get_online_peer_count()}")
    if get_online_peer_count() > 0:
        print_peer_list()

    print("\n✋ GestFlow ready — show your hand to the camera!\n")
    print("Gestures:")
    print("  ✊ FIST        → grab content on screen")
    print("  👉 THROW RIGHT → send to target device")
    print("  👈 THROW LEFT  → send to target device")
    print("  🤏 PINCH       → grab small item")
    print("  🖐️  OPEN PALM   → catch what another machine grabbed (🖖 also works)")
    print("  🤙 CANCEL      → cancel transfer")
    print("  Press Q to quit\n")

    try:
        start_gesture_engine()
    except KeyboardInterrupt:
        pass
    finally:
        print("\nShutting down GestFlow...")
        stop_discovery()
        print("👋 GestFlow stopped")


if __name__ == "__main__":
    run()