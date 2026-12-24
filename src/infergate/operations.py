"""Single-worker gateway limits and allowlisted request telemetry."""

import hashlib
import json
import logging
import math
import os
import time
from collections import deque
from datetime import UTC, datetime

from src.infergate.llama import GatewayError

LOGGER = logging.getLogger("infergate.requests")
LOGGER.setLevel(logging.INFO)
LOGGER.propagate = False
if not LOGGER.handlers:
    LOGGER.addHandler(logging.StreamHandler())


def setting(name, default):
    try:
        value = int(os.environ.get(name, default))
        if value < 1:
            raise ValueError()
        return value
    except ValueError:
        raise RuntimeError(f"{name} must be a positive integer") from None


class Quota:
    """Sliding minute for the one authenticated key supported by this worker."""

    def __init__(self, limit, clock=time.monotonic):
        self.limit = limit
        self.clock = clock
        self.arrivals = deque()

    def consume(self):
        now = self.clock()
        while self.arrivals and self.arrivals[0] <= now - 60:
            self.arrivals.popleft()
        if len(self.arrivals) >= self.limit:
            wait = max(1, math.ceil(self.arrivals[0] + 60 - now))
            raise GatewayError(429, "Request quota exceeded", retry_after=wait)
        self.arrivals.append(now)


def client_id(key):
    return hashlib.sha256(b"infergate log id\0" + key).hexdigest()[:16]


def emit(request_id, status, elapsed_ms, fields):
    LOGGER.info(
        json.dumps(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "event": "gateway_request",
                "request_id": request_id,
                "status": status,
                "total_ms": round(elapsed_ms, 3),
                **fields,
            },
            allow_nan=False,
        )
    )
