"""TMS client: rate limit, retries with backoff, pagination, idempotent writes."""
import collections, hashlib, json, logging, random, threading, time
import httpx

log = logging.getLogger("tms")


class TMSError(Exception):
    """The TMS rejected the request (4xx). Retrying will not help."""
    def __init__(self, status, body):
        super().__init__(f"TMS {status}")
        self.status, self.body = status, body


class TMSUnavailable(Exception):
    """Still failing after all retries. A write may or may not have landed."""


class RateLimiter:
    """Sliding window, one per API key."""
    def __init__(self, limit=28, window=60.0):
        self.limit, self.window = limit, window
        self.hits, self.lock = collections.deque(), threading.Lock()

    def acquire(self):
        while True:
            with self.lock:
                now = time.monotonic()
                while self.hits and now - self.hits[0] >= self.window:
                    self.hits.popleft()
                if len(self.hits) < self.limit:
                    self.hits.append(now)
                    return
                wait = self.window - (now - self.hits[0])
            time.sleep(wait)


_limiters, _limiters_lock = {}, threading.Lock()


def idempotency_key(ndr_id, action, payload):
    """Same intent -> same key, so any retry (even after a restart) is deduped."""
    raw = json.dumps([ndr_id, action, payload], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()


class TMSClient:
    def __init__(self, base_url, api_key, *, max_attempts=6, backoff=0.5, rate_limit=28, transport=None):
        self.max_attempts, self.backoff = max_attempts, backoff
        with _limiters_lock:
            self.limiter = _limiters.setdefault((base_url, api_key), RateLimiter(rate_limit))
        self.http = httpx.Client(base_url=base_url, timeout=15, transport=transport,
                                 headers={"Authorization": f"Bearer {api_key}"})

    def request(self, method, path, *, json_body=None, params=None, idem=None):
        headers = {"Idempotency-Key": idem} if idem else None
        last = "no attempt"
        for attempt in range(self.max_attempts):
            self.limiter.acquire()
            delay = min(self.backoff * 2 ** attempt, 8) * random.uniform(0.7, 1.3)
            try:
                r = self.http.request(method, path, json=json_body, params=params, headers=headers)
            except httpx.TransportError as e:
                last = type(e).__name__
            else:
                if r.status_code < 300:
                    try:
                        return r.json()
                    except ValueError:
                        return {}
                if r.status_code == 429:
                    try:
                        delay = float(r.headers.get("Retry-After", delay))
                    except ValueError:
                        pass
                elif r.status_code < 500:
                    raise TMSError(r.status_code, r.text[:300])
                last = str(r.status_code)
            log.warning("retry %s %s after %s (attempt %d)", method, path.split("?")[0], last, attempt + 1)
            if attempt < self.max_attempts - 1:
                time.sleep(delay)
        raise TMSUnavailable(last)

    # reads
    def iter_ndr(self, status="open", per_page=50, max_pages=100):
        page = 1
        while page and max_pages:
            data = self.request("GET", "/v1/ndr", params={"status": status, "page": page, "per_page": per_page})
            yield from _items(data)
            page, max_pages = data.get("next_page"), max_pages - 1

    def get_ndr(self, awb):
        data = self.request("GET", "/v1/ndr", params={"awb": awb})
        items = _items(data)
        for it in items:
            if it.get("awb") == awb:
                return it
        return None

    def shipment(self, awb):
        return self.request("GET", f"/v1/shipments/{awb}")

    def pincode(self, pin):
        try:
            return self.request("GET", f"/v1/pincodes/{pin}")
        except TMSError as e:
            if e.status in (400, 404, 422):
                return {"serviceable": False}
            raise

    # writes
    def write(self, awb, action, payload, idem):
        path = {"reattempt": "reattempt", "address": "address", "payment": "payment-mode",
                "rto": "rto", "opt_out": "opt-out"}[action]
        return self.request("POST", f"/v1/shipments/{awb}/{path}", json_body=payload, idem=idem)


def _items(data):
    """Tolerate the common list envelopes until the real response shape is confirmed."""
    if isinstance(data, list):
        return data
    for k in ("data", "items", "results", "ndr", "ndrs", "events"):
        if isinstance(data.get(k), list):
            return data[k]
    return [data] if data.get("awb") else []
