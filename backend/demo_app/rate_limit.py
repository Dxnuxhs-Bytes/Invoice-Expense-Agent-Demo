from collections import defaultdict, deque
from math import ceil
from threading import Lock
from time import monotonic


MAX_DEMO_REQUESTS = 10
WINDOW_SECONDS = 300
BLOCK_SECONDS = 300

_requests = defaultdict(deque)
_blocked_until = {}

_lock = Lock()


def check_demo_rate_limit(client_ip: str) -> int | None:
    now = monotonic()

    with _lock:
        blocked_until = _blocked_until.get(client_ip)

        if blocked_until is not None:
            if now < blocked_until:
                return max(1, ceil(blocked_until - now))

            _blocked_until.pop(client_ip, None)
            _requests.pop(client_ip, None)

        requests = _requests.get(client_ip)

        if requests is None:
            return None

        while requests and now - requests[0] >= WINDOW_SECONDS:
            requests.popleft()

        if not requests:
            _requests.pop(client_ip, None)

        return None


def record_demo_request(client_ip: str) -> None:
    now = monotonic()

    with _lock:
        requests = _requests[client_ip]

        while requests and now - requests[0] >= WINDOW_SECONDS:
            requests.popleft()

        requests.append(now)

        if len(requests) >= MAX_DEMO_REQUESTS:
            _blocked_until[client_ip] = now + BLOCK_SECONDS
