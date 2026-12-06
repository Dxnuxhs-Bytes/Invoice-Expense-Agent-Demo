from collections import defaultdict, deque
from math import ceil
from threading import Lock
from time import monotonic


MAX_FAILED_ATTEMPTS = 10
WINDOW_SECONDS = 300
BLOCK_SECONDS = 300

_failed_attempts = defaultdict(deque)
_blocked_until = {}

_lock = Lock()


def get_login_retry_after(client_ip: str) -> int | None:
    now = monotonic()

    with _lock:
        blocked_until = _blocked_until.get(client_ip)

        if blocked_until is not None:
            if now < blocked_until:
                return max(1, ceil(blocked_until - now))

            _blocked_until.pop(client_ip, None)
            _failed_attempts.pop(client_ip, None)

        attempts = _failed_attempts.get(client_ip)

        if attempts is None:
            return None

        while attempts and now - attempts[0] >= WINDOW_SECONDS:
            attempts.popleft()

        if not attempts:
            _failed_attempts.pop(client_ip, None)

        return None


def record_failed_login(client_ip: str) -> None:
    now = monotonic()

    with _lock:
        attempts = _failed_attempts[client_ip]

        while attempts and now - attempts[0] >= WINDOW_SECONDS:
            attempts.popleft()

        attempts.append(now)

        if len(attempts) >= MAX_FAILED_ATTEMPTS:
            _blocked_until[client_ip] = now + BLOCK_SECONDS


def clear_failed_logins(client_ip: str) -> None:
    with _lock:
        _failed_attempts.pop(client_ip, None)
        _blocked_until.pop(client_ip, None)
