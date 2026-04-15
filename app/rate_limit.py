import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from app.config import settings


request_log: dict[str, deque[float]] = defaultdict(deque)


def rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    key = f"{client_ip}:{request.url.path}"
    now = time.time()
    window_start = now - 60
    hits = request_log[key]

    while hits and hits[0] < window_start:
        hits.popleft()

    if len(hits) >= settings.max_requests_per_minute:
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again in a minute.")

    hits.append(now)
