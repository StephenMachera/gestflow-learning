# ==========================================
# GESTFLOW OFFER MANAGER
# ==========================================
# Sender side of the grab -> catch flow.
#   → A grab opens one offer with a short random ID
#   → The offer expires on its own after OFFER_TTL_SECONDS
#   → A catch takes the offer exactly once
# ==========================================
import threading
import time
import uuid

OFFER_TTL_SECONDS = 30

_lock  = threading.Lock()
_offer = None
_timer = None
_on_consumed = None


def set_consumed_callback(fn):
    """main.py registers a function that runs after an offer is caught."""
    global _on_consumed
    _on_consumed = fn


def create_offer(packet):
    global _offer, _timer
    with _lock:
        if _timer:
            _timer.cancel()
        offer_id = uuid.uuid4().hex[:6].upper()
        _offer = {
            'id': offer_id,
            'packet': packet,
            'expires_at': time.time() + OFFER_TTL_SECONDS,
        }
        _timer = threading.Timer(OFFER_TTL_SECONDS, _expire, args=(offer_id,))
        _timer.daemon = True
        _timer.start()
        return offer_id


def _expire(offer_id):
    global _offer
    with _lock:
        if _offer and _offer['id'] == offer_id:
            _offer = None
            print(f"\n⌛ Offer {offer_id} expired")


def get_active_offer():
    with _lock:
        if _offer and time.time() < _offer['expires_at']:
            return dict(_offer)
        return None


def cancel_offer():
    global _offer, _timer
    with _lock:
        if _timer:
            _timer.cancel()
        _offer = None
        _timer = None


def consume_offer(offer_id):
    """Returns the packet once if the ID matches and the offer is alive."""
    global _offer, _timer
    packet = None
    with _lock:
        if _offer and _offer['id'] == offer_id and time.time() < _offer['expires_at']:
            packet = _offer['packet']
            _offer = None
            if _timer:
                _timer.cancel()
                _timer = None
    if packet is not None and _on_consumed:
        try:
            _on_consumed()
        except Exception as e:
            print(f"⚠️  Offer callback error: {e}")
    return packet