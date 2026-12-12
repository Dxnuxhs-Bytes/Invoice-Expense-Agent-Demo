import os
import sys
from urllib.request import urlopen

port = os.getenv("PORT", "10000")
url = f"http://127.0.0.1:{port}/health"

try:
    with urlopen(url, timeout=4) as response:
        if response.status != 200:
            raise RuntimeError(
                f"Unexpected health status: {response.status}"
            )
except Exception as exc:
    print(f"Health check failed: {exc}", file=sys.stderr)
    sys.exit(1)

sys.exit(0)