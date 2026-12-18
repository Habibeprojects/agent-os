"""Script route: the MCP and a Google Ads Script meet in one private Google Sheet. Stdlib only."""
import base64
import datetime as dt
import hashlib
import json
import pathlib
import re
import time
import urllib.parse

SCOPE = "https://www.googleapis.com/auth/spreadsheets"
SHEETS = "https://sheets.googleapis.com/v4/spreadsheets"
CHUNK = 40000
TOUCH_SECONDS = 86400
STALE_WARN_SECONDS = 2 * 3600
QUEUE_HOURS = 3
LATE_SECONDS = 2700
RANK = ["duplicate", "approved", "expired", "refused", "state_changed", "failed", "unknown", "running", "done"]
TABS = {"meta": ["key", "value"],
        "standing": ["key", "query", "core", "added", "last_asked"],
        "results": ["key", "part", "parts", "status", "ran_at", "rows", "chunk"],
        "queue": ["id", "customer_id", "created", "status", "approval", "note", "n_ops", "done_at", "result", "preview"],
        "payloads": ["id", "part", "parts", "chunk"]}
RUN_HINT = "Google Ads > Tools > Bulk actions > Scripts > 'Ads MCP bridge' > Run"
SHA256_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")


class ApiError(Exception):
    pass


class Pending(ApiError):
    pass


def _tlv(b, i=0):
    tag, n, i = b[i], b[i + 1], i + 2
    if n & 0x80:
        k = n & 0x7F
        n, i = int.from_bytes(b[i:i + k], "big"), i + k
    return tag, b[i:i + n], i + n


def _children(b):
    out, i = [], 0
    while i < len(b):
        tag, val, i = _tlv(b, i)
        out.append((tag, val))
    return out


def rsa_key(pem):
    body = "".join(line for line in pem.strip().splitlines() if "-----" not in line)
    parts = _children(_tlv(base64.b64decode(body))[1])
    if len(parts) == 3 and parts[2][0] == 0x04:
        parts = _children(_tlv(parts[2][1])[1])
    if len(parts) < 4:
        raise ApiError("BAD_KEY: the service account file has no usable RSA key")
    return int.from_bytes(parts[1][1], "big"), int.from_bytes(parts[2][1], "big"), int.from_bytes(parts[3][1], "big")


def rs256(pem, msg):
    n, _, d = rsa_key(pem)
    k = (n.bit_length() + 7) // 8
    t = SHA256_PREFIX + hashlib.sha256(msg).digest()
    em = b"\x00\x01" + b"\xff" * (k - len(t) - 3) + b"\x00" + t
    return pow(int.from_bytes(em, "big"), d, n).to_bytes(k, "big")


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def jwt(sa, now):
    head = b64u(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claims = b64u(json.dumps({"iss": sa["client_email"], "scope": SCOPE, "aud": sa["token_uri"], "iat": int(now), "exp": int(now) + 3000}).encode())
    return f"{head}.{claims}." + b64u(rs256(sa["private_key"], f"{head}.{claims}".encode()))


def qkey(query):
    return hashlib.sha1(" ".join(str(query).split()).encode()).hexdigest()[:12]


def chunks(text):
    return ["J:" + text[i:i + CHUNK] for i in range(0, max(len(text), 1), CHUNK)]


def unchunk(parts):
    return "".join(str(p)[2:] if str(p).startswith("J:") else str(p) for p in parts)


def secs(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def hm(ts):
    ts = secs(ts)
    return dt.datetime.fromtimestamp(ts).strftime("%H:%M") if ts else "never"


class Sheets:
    def __init__(self, sheet_id, sa, transport):
        self.id, self.sa, self.transport, self._tok = sheet_id, sa, transport, (None, 0)

    def token(self):
        if self._tok[0] and time.time() < self._tok[1] - 60:
            return self._tok[0]
        st, txt = self.transport("POST", self.sa["token_uri"], {"Content-Type": "application/x-www-form-urlencoded"},
                                 {"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": jwt(self.sa, time.time())})
        try:
            j = json.loads(txt)
        except ValueError:
            j = {}
        if st != 200 or "access_token" not in j:
            raise ApiError(f"SHEET_SIGN_IN_FAILED: HTTP {st} {j.get('error', '')} {str(j.get('error_description', ''))[:160]}")
        self._tok = (j["access_token"], time.time() + int(j.get("expires_in", 3000)))
        return self._tok[0]

    def call(self, method, path, body=None):
        st, txt = self.transport(method, f"{SHEETS}/{self.id}{path}", {"Authorization": f"Bearer {self.token()}", "Content-Type": "application/json"}, body)
        if st != 200:
            try:
                msg = json.loads(txt).get("error", {}).get("message", "")
            except (ValueError, AttributeError):
                msg = txt
            hint = f" Share the sheet with {self.sa.get('client_email')} as editor." if st == 403 else ""
            raise ApiError(f"SHEET: HTTP {st}: {str(msg)[:200]}{hint}")
        return json.loads(txt) if txt.strip() else {}

    def get(self, tabs):
        qs = urllib.parse.urlencode([("ranges", t) for t in tabs] + [("valueRenderOption", "UNFORMATTED_VALUE")])
        out = self.call("GET", f"/values:batchGet?{qs}").get("valueRanges", [])
        return {t: (v.get("values") or [])[1:] for t, v in zip(tabs, out)}

    def append(self, tab, rows):
        rng = urllib.parse.quote(f"{tab}!A1", safe="")
        self.call("POST", f"/values/{rng}:append?valueInputOption=RAW&insertDataOption=INSERT_ROWS", {"values": rows})

    def update(self, rng, rows):
        self.call("PUT", f"/values/{urllib.parse.quote(rng, safe='')}?valueInputOption=RAW", {"values": rows})

    def ensure_tabs(self):
        have = {s["properties"]["title"] for s in self.call("GET", "?fields=sheets.properties.title").get("sheets", [])}
        new = [t for t in TABS if t not in have]
        if new:
            self.call("POST", ":batchUpdate", {"requests": [{"addSheet": {"properties": {"title": t}}} for t in new]})
        for t in new:
            self.update(f"{t}!A1", [TABS[t]])
        return new


class Bridge:
    def __init__(self, acct, transport):
        b = acct.get("bridge") or {}
        sa_path = pathlib.Path(str(b.get("service_account", ""))).expanduser()
        try:
            sa = json.loads(sa_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise ApiError(f"BRIDGE_NOT_SET_UP: no readable service account file for account '{acct.get('alias')}'. Run ads_status.")
        if not b.get("sheet_id"):
            raise ApiError(f"BRIDGE_NOT_SET_UP: no sheet_id for account '{acct.get('alias')}'. Run ads_status.")
        self.acct, self.cid = acct, acct["customer_id"]
        self.sheets = Sheets(b["sheet_id"], sa, transport)
        self._snap = (None, 0)

    def snap(self, fresh=False):
        if fresh or not self._snap[0] or time.time() - self._snap[1] > 20:
            self._snap = (self.sheets.get(["meta", "standing", "results", "queue"]), time.time())
        return self._snap[0]

    def meta(self):
        return {str(r[0]): r[1] for r in self.snap()["meta"] if len(r) > 1}

    def standing(self):
        return {str(r[0]): {"row": n, "query": r[1] if len(r) > 1 else "", "core": len(r) > 2 and str(r[2]) == "1",
                            "last_asked": secs(r[4]) if len(r) > 4 else 0.0}
                for n, r in enumerate(self.snap()["standing"], 2) if r and r[0]}

    def retire(self, keep):
        keys = {qkey(q) for q in keep}
        old = [st for k, st in self.standing().items() if st["core"] and k not in keys]
        for st in old:
            self.sheets.update(f"standing!C{st['row']}", [["0", 1, 1]])
        if old:
            self._snap = (None, 0)
        return len(old)

    def results(self):
        by = {}
        for r in self.snap()["results"]:
            if len(r) >= 7 and r[0]:
                d = by.setdefault(str(r[0]), {"status": str(r[3]), "ran_at": secs(r[4]), "parts": {}})
                d["parts"][int(secs(r[1]))] = r[6]
        return by

    def stamp(self):
        m = self.meta()
        end = secs(m.get("last_run_end"))
        if not end:
            return f"The Ads script has not finished a run yet. Start one: {RUN_HINT}."
        wrote = max((r["ran_at"] for r in self.results().values()), default=0)
        if wrote and end - wrote > LATE_SECONDS:
            return (f"OLD DATA: these numbers are from {dt.datetime.fromtimestamp(wrote):%d %b %H:%M}. The script ran at {hm(end)} but could not write new results: "
                    f"{str(m.get('last_error') or 'no reason given')[:200]}")
        age = time.time() - end
        line = f"data from the Ads script, {hm(end)} ({int(age // 60)} min ago)"
        if age > STALE_WARN_SECONDS:
            line += f". WARNING: no run for {age / 3600:.1f} h, check the script's hourly schedule ({RUN_HINT})"
        return line

    def register(self, queries, core=False):
        have = self.standing()
        now = int(time.time())
        new = [[qkey(q), q, "1" if core else "0", now, now] for q in dict.fromkeys(queries) if qkey(q) not in have]
        old = {k: have[k] for k in map(qkey, queries) if k in have}
        for st in old.values():
            if core and not st["core"]:
                self.sheets.update(f"standing!C{st['row']}", [["1", now, now]])
            elif not st["core"] and now - st["last_asked"] > TOUCH_SECONDS:
                self.sheets.update(f"standing!E{st['row']}", [[now]])
            else:
                continue
            self._snap = (None, 0)
        if new:
            self.sheets.append("standing", new)
            self._snap = (None, 0)
        return len(new)

    def search(self, query):
        key = qkey(query)
        res = self.results().get(key)
        if res is None:
            self.register([query])
            m = self.meta()
            raise Pending("PENDING: the Ads script has not run this query yet. It is now on its list and runs every hour "
                          f"(last run {hm(secs(m.get('last_run_end')))}). To get it now: {RUN_HINT}. Then ask again.")
        st = self.standing().get(key)
        if st and time.time() - st["last_asked"] > TOUCH_SECONDS:
            self.sheets.update(f"standing!E{st['row']}", [[int(time.time())]])
        try:
            data = json.loads(unchunk(res["parts"][k] for k in sorted(res["parts"])))
        except ValueError:
            raise ApiError("BRIDGE_BUSY: the Ads script is writing its results right now. Ask again in a minute.")
        if res["status"] != "ok":
            raise ApiError(f"GOOGLE_ADS_REFUSED_QUERY: {str((data or {}).get('error', ''))[:600]}\nquery: {' '.join(query.split())[:300]}")
        return data

    def enqueue(self, change_id, items, approval, note, ceiling=None, purses=None):
        payload = json.dumps({"purses": {k: round(v * 1e6) for k, v in (purses or {}).items()}, "ceiling_micros": None if ceiling is None else round(ceiling * 1e6), "items": [{k: i.get(k) for k in ("what", "field", "before", "after", "ops", "check")} for i in items]}, ensure_ascii=False)
        parts = chunks(payload)
        self.sheets.append("payloads", [[change_id, n, len(parts), p] for n, p in enumerate(parts, 1)])
        self.sheets.append("queue", [[change_id, self.cid, int(time.time()), "approved", str(approval), str(note or ""),
                                      sum(len(i["ops"]) for i in items), "", "", ""]])
        self._snap = (None, 0)

    def outcome(self, change_id):
        mine = [list(r) + [""] * (10 - len(r)) for r in self.snap(fresh=True)["queue"] if r and str(r[0]) == str(change_id)]
        if not mine:
            return None
        r = max(mine, key=lambda x: RANK.index(str(x[3])) if str(x[3]) in RANK else RANK.index("failed"))
        out = {"status": str(r[3]), "done_at": secs(r[7]), "result": {}, "preview": {}}
        for k, cell in (("result", r[8]), ("preview", r[9])):
            if cell:
                try:
                    out[k] = json.loads(unchunk([cell]))
                except ValueError:
                    out[k] = {"error": str(cell)[:300]}
        return out

    def failures(self):
        st, out = self.standing(), []
        for key, res in self.results().items():
            if res["status"] != "ok":
                try:
                    err = json.loads(unchunk(res["parts"][k] for k in sorted(res["parts"]))).get("error", "")
                except (ValueError, AttributeError):
                    err = "unreadable result"
                out.append((" ".join(str(st.get(key, {}).get("query", key)).split())[:110], str(err)[:260]))
        return out


def resolve_dates(query, today=None):
    today = today or dt.date.today()
    return re.sub(r"\{\{TODAY(?:-(\d+))?\}\}", lambda m: (today - dt.timedelta(days=int(m[1] or 0))).isoformat(), query)
