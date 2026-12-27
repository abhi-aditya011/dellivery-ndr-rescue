import json, os, sqlite3, threading, time

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY, tenant TEXT, awb TEXT, ndr_id TEXT, brand TEXT, reason TEXT,
  lang TEXT, status TEXT, state TEXT, ctx TEXT, outcome TEXT, phone_hash TEXT, reminded INTEGER DEFAULT 0, tokens INTEGER DEFAULT 0,
  created REAL, updated REAL, resolved REAL);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, conv TEXT, sender TEXT, text TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS timeline(id INTEGER PRIMARY KEY, tenant TEXT, awb TEXT, ts REAL, type TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS writes(key TEXT PRIMARY KEY, tenant TEXT, ndr_id TEXT, awb TEXT, conv TEXT, action TEXT,
  payload TEXT, status TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS optouts(tenant TEXT, phone_hash TEXT, ts REAL, PRIMARY KEY(tenant, phone_hash));
CREATE TABLE IF NOT EXISTS tenants(tenant TEXT PRIMARY KEY, api_key TEXT);
"""


class DB:
    def __init__(self, path=None):
        path = path or os.getenv("DB_PATH", "ndr.db")
        self.lock = threading.RLock()
        self.c = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.c.row_factory = sqlite3.Row
        self.c.executescript(SCHEMA)

    def q(self, sql, *args):
        with self.lock:
            return [dict(r) for r in self.c.execute(sql, args).fetchall()]

    def one(self, sql, *args):
        rows = self.q(sql, *args)
        return rows[0] if rows else None

    def message(self, conv, sender, text):
        self.q("INSERT INTO messages(conv,sender,text,ts) VALUES(?,?,?,?)", conv, sender, text, time.time())

    def event(self, tenant, awb, type_, **detail):
        self.q("INSERT INTO timeline(tenant,awb,ts,type,detail) VALUES(?,?,?,?,?)",
               tenant, awb, time.time(), type_, json.dumps(detail, ensure_ascii=False, default=str))

    def save(self, conv):
        cols = [k for k in conv if k != "id"]
        conv["updated"] = time.time()
        self.q(f"UPDATE conversations SET {','.join(k + '=?' for k in cols)} WHERE id=?", *[conv[k] for k in cols], conv["id"])
