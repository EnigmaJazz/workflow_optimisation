#!/usr/bin/env python3
"""Host-side usage ledger (criteria S2-S11, docs/specs/multi-tier-orchestration.md section 10).

Stores usage counts only (never message content) in sqlite at $USAGE_LEDGER_DB
(default ~/.local/state/usage-ledger/ledger.sqlite). Standard library only.

Commands: sync, ingest-claude, ingest-codex, ingest-opencode, record, report, check,
route, work, rollup. `work start|end|list` records pieces of work and gives each one its share
of the quota percentage of each subscription; `work list` never writes the ledger. `rollup` derives per-day and period usage, quota and coverage from inclusive
Europe/London calendar days (`--from`/`--to`); it never writes the ledger. Limits are
stated, never enforced: cost-only subscriptions have no known budget, Antigravity and
Jev ceilings are unknown, and historical Claude five-hour windows are legacy report
proxies, not quotas.
`sync` is the v2 incremental path: the usage table is schema version 2 (nullable
`agent`/`cost_usd`, no content columns) and a cursor table stores allow-listed JSON
marks. JSONL files are skipped when (size, mtime_ns, since_floor) is unchanged; this
heuristic accepts two documented limitations: a same-size/same-mtime content edit is
missed, and a touch with unchanged content re-reads the file (rows stay unchanged).
Proxy/V2 reads overlap the last six hours and retry pending V2 ids by indexed id, so
there is no full change-data-capture for arbitrary amendments older than that overlap;
use an explicit `--since` to replay a bounded window. A `quota` table in the same
schema version 2 keeps numeric quota samples from read-only proxy poll coverage,
Codex rate-limit payloads and the last rendered Claude statusline line; the
statusline root is read only and never written. `check` exit code: 0 ok,
1 downgrade-model, 2 skip-tier3 (worst subscription), 3 bad config or an incompatible
source.
"""

import argparse
import bisect
import glob
import json
import math
import os
import re
import sqlite3
import statistics
import subprocess
import sys
import uuid
from pathlib import Path
from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - older interpreters
    ZoneInfo = None

SCHEMA_VERSION = 2
TOKENS = ("input", "output", "cache_read", "cache_write")
COLS = ("source key ts subscription tier kind session model project stage calls "
        "input output cache_read cache_write agent cost_usd").split()
SCHEMA = """CREATE TABLE IF NOT EXISTS usage (
  source TEXT NOT NULL, key TEXT NOT NULL, ts TEXT NOT NULL, subscription TEXT NOT NULL, tier TEXT,
  kind TEXT NOT NULL DEFAULT 'usage', session TEXT, model TEXT, project TEXT, stage TEXT,
  calls INTEGER NOT NULL DEFAULT 1, input INTEGER NOT NULL DEFAULT 0, output INTEGER NOT NULL DEFAULT 0,
  cache_read INTEGER NOT NULL DEFAULT 0, cache_write INTEGER NOT NULL DEFAULT 0,
  agent TEXT, cost_usd REAL, PRIMARY KEY (source, key))"""
CURSOR_SCHEMA = """CREATE TABLE IF NOT EXISTS cursor (
  source TEXT NOT NULL, path TEXT NOT NULL, mark TEXT NOT NULL, PRIMARY KEY (source, path))"""
SOURCES = ("claude", "codex", "opencode", "opencode-v2")
BACKENDS = {"go": "opencode-go", "cc": "opencode-cc"}  # only proxy backends the ledger contracts for
V2_PROVIDERS = {"openai": "openai", "google": "google", "deepseek": "deepseek"}
TSV_COLS = ("source", "status", "inserted", "updated", "unchanged", "last_seen")
JSON_COLS = (*TSV_COLS, "rejected")
STATES = ("ok", "downgrade-model", "skip-tier3")
OVERLAP_MS = 6 * 3600 * 1000  # proxy/V2 re-read overlap; pending ids are retried separately
QUOTA_COLS = ("source", "subscription", "window", "ts", "used_pct", "resets_at", "cap_usd")
PROXY_WINDOWS = (("fiveHour", "5h"), ("weekly", "7d"), ("monthly", "month"))
CODEX_WINDOWS = {300: "5h", 10080: "7d"}  # rate-limit window_minutes -> ledger window
STATUSLINE_SEGMENT = r"[0-9]+[dhm](?: [0-9]+[dhm])*"
STATUSLINE_LINE = re.compile(
    rf"^session (?P<session>[0-9]{{1,3}})%(?:, resets in (?P<session_reset>{STATUSLINE_SEGMENT}))?"
    rf" · week (?P<week>[0-9]{{1,3}})%(?:, resets in (?P<week_reset>{STATUSLINE_SEGMENT}))?$")
QUOTA_SCHEMA = """CREATE TABLE IF NOT EXISTS quota (
  source TEXT NOT NULL, subscription TEXT NOT NULL,
  window TEXT NOT NULL CHECK (window IN ('5h','7d','month')), ts TEXT NOT NULL,
  used_pct REAL NOT NULL CHECK (used_pct >= 0 AND used_pct <= 100),
  resets_at TEXT, cap_usd REAL CHECK (cap_usd IS NULL OR cap_usd >= 0),
  PRIMARY KEY (source, subscription, window, ts))"""
WORK_SCHEMA = """CREATE TABLE IF NOT EXISTS work (
  name TEXT PRIMARY KEY, project TEXT NOT NULL, folders TEXT NOT NULL,
  size TEXT NOT NULL CHECK (size IN ('small','medium','large')),
  started_at TEXT NOT NULL, ended_at TEXT, result TEXT CHECK (result IN ('done','dropped')),
  estimate TEXT NOT NULL)"""


class LedgerError(Exception):
    """Unusable ledger database (future schema version or failed migration)."""


class MissingSource(Exception):
    """Configured source path does not exist: visible, not an error."""


class BadSource(Exception):
    """Configured source exists but is unreadable or schema-incompatible; message stays redacted."""


# --------------------------------------------------------------------------- time

def _tz():
    if ZoneInfo:
        try:
            return ZoneInfo("Europe/London")
        except Exception:  # pragma: no cover - missing tzdata
            pass
    return timezone.utc


def parse_ts(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return datetime.fromtimestamp(value / 1000, timezone.utc)
    d = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)


def iso_utc(value):
    return parse_ts(value).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def epoch_ms(value):
    return int(parse_ts(value).timestamp() * 1000)


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def since_floor(value):
    """Resolve --since (Europe/London calendar day) or the default 14-local-day floor."""
    tz = _tz()
    if value:
        try:
            day = datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            die("bad --since (expected YYYY-MM-DD)")
    else:
        day = datetime.now(tz).date() - timedelta(days=14)
    return int(datetime(day.year, day.month, day.day, tzinfo=tz).timestamp() * 1000), day.isoformat()


# --------------------------------------------------------------------------- storage

def connect():
    path = os.environ.get("USAGE_LEDGER_DB") or os.path.expanduser("~/.local/state/usage-ledger/ledger.sqlite")
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    db = sqlite3.connect(path)
    try:
        migrate(db)
    except Exception:
        db.close()
        raise
    return db


def connect_read_only():
    """For `route` and `work list`: never create, migrate or write the ledger. A missing ledger or quota table reads as empty."""
    # realpath, not abspath: resolve "link/.." the way the kernel does, so the checked and opened file agree
    path = os.path.realpath(os.environ.get("USAGE_LEDGER_DB") or os.path.expanduser("~/.local/state/usage-ledger/ledger.sqlite"))
    if os.path.exists(path):
        db = sqlite3.connect(Path(path).as_uri() + "?mode=ro", uri=True)
        if db.execute("PRAGMA user_version").fetchone()[0] > SCHEMA_VERSION:
            db.close()
            raise LedgerError("future ledger schema version")
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='quota'").fetchone():
            return db
        db.close()
    db = sqlite3.connect(":memory:")
    db.execute(QUOTA_SCHEMA)
    db.execute(SCHEMA)
    return db


def migrate(db):
    """Atomic, idempotent v2 migration. Refuses a future user_version before mutating."""
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version > SCHEMA_VERSION:
        raise LedgerError("future ledger schema version")
    columns = [r[1] for r in db.execute("PRAGMA table_info(usage)")]
    try:
        with db:
            db.execute("BEGIN")
            if not columns:
                db.execute(SCHEMA)
                columns = [r[1] for r in db.execute("PRAGMA table_info(usage)")]
            for column, decl in (("agent", "TEXT"), ("cost_usd", "REAL")):
                if column not in columns:
                    db.execute(f"ALTER TABLE usage ADD COLUMN {column} {decl}")
            if version < SCHEMA_VERSION:
                # One-time: the proxy agent used to be overloaded into `stage`.
                db.execute("UPDATE usage SET agent=COALESCE(agent, stage), stage=NULL WHERE source='opencode'")
            db.execute(CURSOR_SCHEMA)
            db.execute(QUOTA_SCHEMA)
            db.execute(WORK_SCHEMA)
            db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
    except sqlite3.Error:
        db.rollback()
        raise LedgerError("ledger migration failed")


def put(db, **row):
    """The sole usage upsert path; classifies inserted/updated/unchanged without total_changes."""
    v = {c: row.get(c) for c in COLS}
    v["kind"] = v["kind"] or "usage"
    v["calls"] = row.get("calls", 1)
    for c in TOKENS:
        v[c] = v[c] or 0
    old = db.execute(f"SELECT {','.join(COLS)} FROM usage WHERE source=? AND key=?",
                     (v["source"], v["key"])).fetchone()
    if old is None:
        db.execute(f"INSERT INTO usage ({','.join(COLS)}) VALUES ({','.join(':' + c for c in COLS)})", v)
        return "inserted"
    old = dict(zip(COLS, old))
    if v["project"] is None or (old["project"] and v["source"] in ("opencode", "opencode-v2")):  # keep a known folder
        v["project"] = old["project"]
    try:
        stale = parse_ts(old["ts"]) > parse_ts(v["ts"])
    except (ValueError, TypeError):
        stale = str(old["ts"]) > str(v["ts"])
    if stale:  # an old duplicate never replaces a later final record
        return "unchanged"
    if old == v:
        return "unchanged"
    sets = ", ".join(f"{c}=:{c}" for c in COLS if c not in ("source", "key"))
    db.execute(f"UPDATE usage SET {sets} WHERE source=:source AND key=:key", v)
    return "updated"


def put_quota(db, **row):
    """Upsert one quota sample; the primary key is (source, subscription, window, ts)."""
    v = {c: row.get(c) for c in QUOTA_COLS}
    v["used_pct"] = float(v["used_pct"])
    old = db.execute("SELECT used_pct, resets_at, cap_usd FROM quota"
                     " WHERE source=? AND subscription=? AND window=? AND ts=?",
                     (v["source"], v["subscription"], v["window"], v["ts"])).fetchone()
    if old is None:
        db.execute("INSERT INTO quota (source, subscription, window, ts, used_pct, resets_at, cap_usd)"
                   " VALUES (:source, :subscription, :window, :ts, :used_pct, :resets_at, :cap_usd)", v)
        return "inserted"
    if tuple(old) == (v["used_pct"], v["resets_at"], v["cap_usd"]):
        return "unchanged"
    db.execute("UPDATE quota SET used_pct=:used_pct, resets_at=:resets_at, cap_usd=:cap_usd"
               " WHERE source=:source AND subscription=:subscription AND window=:window AND ts=:ts", v)
    return "updated"


def quota_pct(value):
    return (value is not None and not isinstance(value, bool) and isinstance(value, (int, float))
            and math.isfinite(value) and 0 <= value <= 100)


def quota_usd(value):
    return (value is not None and not isinstance(value, bool) and isinstance(value, (int, float))
            and math.isfinite(value) and value >= 0)


def quota_reset(value, epoch=False):
    """Normalize a reset marker to UTC ISO; unavailable or invalid markers stay NULL."""
    if value is None or isinstance(value, bool):
        return None
    try:
        if epoch:
            if not isinstance(value, (int, float)) or not math.isfinite(value):
                return None
            return iso_utc(datetime.fromtimestamp(value, timezone.utc))
        return iso_utc(value)
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def cursor_mark(db, source, path):
    row = db.execute("SELECT mark FROM cursor WHERE source=? AND path=?", (source, path)).fetchone()
    if not row:
        return None
    try:
        mark = json.loads(row[0])
    except ValueError:
        return None
    return mark if isinstance(mark, dict) and mark.get("schema_version") == SCHEMA_VERSION else None


def cursor_marks(db, source):
    out = {}
    for path, raw in db.execute("SELECT path, mark FROM cursor WHERE source=? AND path<>''", (source,)):
        try:
            mark = json.loads(raw)
        except ValueError:
            continue
        if isinstance(mark, dict) and mark.get("schema_version") == SCHEMA_VERSION:
            out[path] = mark
    return out


def write_cursor(db, source, path, mark):
    db.execute("INSERT OR REPLACE INTO cursor (source, path, mark) VALUES (?,?,?)",
               (source, path, json.dumps(mark, sort_keys=True)))


def write_status(db, source, status, rows_seen, rejected, last_seen):
    write_cursor(db, source, "", {"schema_version": SCHEMA_VERSION, "status": status,
                                  "last_attempt": now_iso(), "last_seen": last_seen or None,
                                  "rows_seen": rows_seen, "rejected": rejected})


# --------------------------------------------------------------------------- sources

def table_columns(path, table):
    """Read-only column inspection; never selects rows."""
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            return [r[1] for r in con.execute(f"PRAGMA table_info({table})")]
        finally:
            con.close()
    except (sqlite3.Error, OSError):
        raise BadSource()


def session_dirs(path):
    try:
        if not os.path.isfile(path):
            return {}
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            return session_dirs_conn(con)
        finally:
            con.close()
    except (sqlite3.Error, OSError):
        return {}


def session_dirs_conn(con):
    """Session folders. OpenCode moved its session list to `session_v2`; `session` keeps only the older ones."""
    dirs = {}
    for table in ("session", "session_v2"):
        try:
            if {"id", "directory"} <= {r[1] for r in con.execute(f"PRAGMA table_info({table})")}:
                dirs.update(con.execute(f"SELECT id, directory FROM {table} WHERE directory <> ''"))
        except sqlite3.Error:
            continue
    return dirs


def fill_projects(db, dirs):
    """Add the folder to stored OpenCode rows that have none. A known folder never changes."""
    missing = db.execute("SELECT DISTINCT session FROM usage WHERE project IS NULL"
                         " AND source IN ('opencode', 'opencode-v2')").fetchall()
    db.executemany("UPDATE usage SET project=? WHERE session=? AND project IS NULL"
                   " AND source IN ('opencode', 'opencode-v2')",
                   [(dirs[session], session) for session, in missing if session in dirs])


def jsonl_files(root):
    return sorted(glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True))


def valid_count(value):
    return value is None or (not isinstance(value, bool) and isinstance(value, (int, float))
                             and 0 <= value <= 9223372036854775807 and math.isfinite(value))


def resume_floor(mark, explicit, floor_ms, floor_day):
    if not explicit and mark and mark.get("since_floor"):
        return since_floor(mark["since_floor"])
    return floor_ms, floor_day


def tokens(u):
    return {"input": u.get("input_tokens") or 0, "output": u.get("output_tokens") or 0,
            "cache_read": u.get("cache_read_input_tokens") or 0,
            "cache_write": u.get("cache_creation_input_tokens") or 0}


def resolve(events):
    """Collapse duplicate keys over changed files, newest (ts, file, line) winning."""
    best = {}
    for ev in events:
        order = (parse_ts(ev["ts"]), ev.get("_order", ("", 0)))
        if ev["key"] not in best or order >= best[ev["key"]][0]:
            best[ev["key"]] = (order, ev)
    chosen = []
    for order, ev in best.values():
        chosen.append((order, {k: v for k, v in ev.items() if not k.startswith("_")}))
    chosen.sort(key=lambda item: item[0])
    return [ev for _, ev in chosen]


def claude_events(path, floor_ms):
    events, rejected, seen, last = [], 0, 0, None
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f):
            try:
                d = json.loads(line)
            except ValueError:
                rejected += 1
                continue
            if not isinstance(d, dict):
                rejected += 1
                continue
            m = d.get("message")
            if not isinstance(m, dict):
                continue
            u = m.get("usage")
            if not isinstance(u, dict) or m.get("model") == "<synthetic>":
                continue
            mid, uid, rid = m.get("id"), d.get("uuid"), d.get("requestId")
            if not (mid or uid):
                rejected += 1
                continue
            if not d.get("timestamp"):
                rejected += 1
                continue
            try:
                ts = iso_utc(d["timestamp"])
            except (ValueError, TypeError, OverflowError, OSError):
                rejected += 1
                continue
            seen += 1
            if last is None or parse_ts(ts) > parse_ts(last):
                last = ts
            main = [u.get("input_tokens"), u.get("output_tokens"),
                    u.get("cache_read_input_tokens"), u.get("cache_creation_input_tokens")]
            iterations = u.get("iterations")
            if (any(not valid_count(v) for v in main)
                    or (iterations is not None and not isinstance(iterations, list))):
                rejected += 1
                continue
            if any(not isinstance(it, dict) for it in (iterations or [])):
                rejected += 1
                continue
            if epoch_ms(ts) < floor_ms:
                continue
            key = f"{mid or uid}:{rid or ''}"
            common = dict(source="claude", ts=ts, subscription="claude", tier=None, session=d.get("sessionId"),
                          project=d.get("cwd"), agent=d.get("agentId"), cost_usd=None, calls=1)
            events.append(dict(common, key=key, kind="usage", model=m.get("model"), **tokens(u),
                               _order=(path, n)))
            for i, it in enumerate(u.get("iterations") or []):
                if not isinstance(it, dict) or it.get("type") != "advisor_message":
                    continue
                vals = [it.get("input_tokens"), it.get("output_tokens"),
                        it.get("cache_read_input_tokens"), it.get("cache_creation_input_tokens")]
                if any(not valid_count(v) for v in vals):
                    rejected += 1
                    continue
                events.append(dict(common, key=f"{key}:adv{i}", kind="advisor", model=it.get("model"),
                                   **tokens(it), _order=(path, n, i)))
    return events, rejected, seen, last


def codex_events(path, floor_ms):
    meta = {"total": None}
    events, rejected, seen, last = [], 0, 0, None
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f):
            try:
                d = json.loads(line)
            except ValueError:
                rejected += 1
                continue
            if not isinstance(d, dict):
                rejected += 1
                continue
            p = d.get("payload") if isinstance(d.get("payload"), dict) else {}
            if d.get("type") == "session_meta":
                meta["session"], meta["cwd"] = p.get("id"), p.get("cwd")
            elif d.get("type") == "turn_context":
                meta["model"] = p.get("model")
            elif p.get("type") == "token_count":
                info = p.get("info")
                if not isinstance(info, dict):
                    continue
                total = info.get("total_token_usage")
                if total is None or total == meta.get("total"):
                    continue
                meta["total"] = total
                u = info.get("last_token_usage")
                if not isinstance(u, dict):
                    continue
                vals = [u.get("input_tokens"), u.get("cached_input_tokens"),
                        u.get("output_tokens"), u.get("cache_write_input_tokens")]
                cached = u.get("cached_input_tokens") or 0
                if any(not valid_count(v) for v in vals) or cached > (u.get("input_tokens") or 0):
                    rejected += 1
                    continue
                if not (u.get("input_tokens") or u.get("output_tokens")):
                    continue
                if not d.get("timestamp"):
                    rejected += 1
                    continue
                try:
                    ts = iso_utc(d["timestamp"])
                except (ValueError, TypeError, OverflowError, OSError):
                    rejected += 1
                    continue
                seen += 1
                if last is None or parse_ts(ts) > parse_ts(last):
                    last = ts
                if epoch_ms(ts) < floor_ms:
                    continue
                events.append(dict(source="codex", key=f"{os.path.basename(path)}:{n}", ts=ts,
                                   subscription="openai", tier=None, kind="usage", session=meta.get("session"),
                                   model=meta.get("model"), project=meta.get("cwd"), stage=None, calls=1,
                                   input=(u.get("input_tokens") or 0) - cached,
                                   output=u.get("output_tokens") or 0, cache_read=cached,
                                   cache_write=u.get("cache_write_input_tokens") or 0,
                                   agent=None, cost_usd=None, _order=(path, n)))
    return events, rejected, seen, last


def jsonl_sync(db, source, root, explicit_since, floor_ms, floor_day, parser, insert=put):
    if not os.path.isdir(root):
        raise MissingSource()
    marks = cursor_marks(db, source)
    counts = {"inserted": 0, "updated": 0, "unchanged": 0}
    events, rejected, seen, skipped, ok, last, updates = [], 0, 0, 0, True, None, {}
    for path in jsonl_files(root):
        try:
            st = os.stat(path)
        except OSError:
            ok = False
            continue
        mark = marks.get(path)
        file_floor, file_day = resume_floor(mark, explicit_since, floor_ms, floor_day)
        if (not explicit_since and mark and mark.get("size") == st.st_size
                and mark.get("mtime_ns") == st.st_mtime_ns and mark.get("since_floor") == file_day):
            skipped += 1
            continue
        try:
            found, bad, count, file_last = parser(path, file_floor)
        except OSError:
            ok = False
            continue
        events.extend(found)
        rejected += bad
        seen += count
        if file_last and (last is None or parse_ts(file_last) > parse_ts(last)):
            last = file_last
        updates[path] = {"schema_version": SCHEMA_VERSION, "size": st.st_size,
                         "mtime_ns": st.st_mtime_ns, "since_floor": file_day}
    for ev in resolve(events):
        counts[insert(db, **ev)] += 1
    for path, mark in updates.items():
        write_cursor(db, source, path, mark)
    return counts, last, seen, rejected, skipped, ok


def proxy_events(db, proxy, bound_ms, strict, opencode_db):
    if not os.path.isfile(proxy):
        raise MissingSource()
    columns = table_columns(proxy, "requests")
    required = ("id", "started_at", "session_key", "agent", "requested_model", "logical_model",
                "backend", "fresh_in", "cache_read", "cache_write", "output")
    if not all(c in columns for c in required):
        raise BadSource()
    cost = "cost_usd" if "cost_usd" in columns else "NULL"
    bound = iso_utc(bound_ms) if bound_ms >= 0 else "1970-01-01T00:00:00.000Z"
    sql = (f"SELECT id, started_at, session_key, agent, COALESCE(logical_model, requested_model), backend,"
           f" fresh_in, cache_read, cache_write, output, {cost} FROM requests"
           f" WHERE started_at >= ? ORDER BY started_at, id")
    try:
        con = sqlite3.connect(f"file:{proxy}?mode=ro", uri=True)
        try:
            rows = con.execute(sql, (bound,)).fetchall()
        finally:
            con.close()
    except sqlite3.Error:
        raise BadSource()
    dirs = session_dirs(opencode_db)
    counts = {"inserted": 0, "updated": 0, "unchanged": 0}
    seen = rejected = 0
    last = None
    watermark = max(bound_ms, 0)
    for r in rows:
        try:
            ts = iso_utc(r[1])
            moment = parse_ts(ts)
        except (ValueError, TypeError, OverflowError, OSError):
            rejected += 1
            continue
        seen += 1
        if last is None or moment > parse_ts(last):
            last = ts
        watermark = max(watermark, int(moment.timestamp() * 1000))
        if bound_ms >= 0 and int(moment.timestamp() * 1000) < bound_ms:
            continue
        backend = r[5]
        if strict and backend not in BACKENDS:
            rejected += 1
            continue
        vals = [r[6], r[7], r[8], r[9]]
        if any(not valid_count(v) for v in vals):
            rejected += 1
            continue
        subscription = BACKENDS.get(backend, f"opencode-{backend}") if not strict else BACKENDS[backend]
        ev = dict(source="opencode", key=str(r[0]), ts=ts, subscription=subscription, tier="5", kind="usage",
                  session=r[2], model=r[4], project=dirs.get(r[2]), stage=None, calls=1,
                  input=r[6] or 0, cache_read=r[7] or 0, cache_write=r[8] or 0, output=r[9] or 0,
                  agent=r[3], cost_usd=r[10])
        counts[put(db, **ev)] += 1
    return counts, last, seen, rejected, watermark


def proxy_sync(db, a, floor_ms, floor_day):
    path = a.proxy
    if not os.path.isfile(path):
        raise MissingSource()
    mark = cursor_mark(db, "opencode", path) or {}
    floor_ms, floor_day = resume_floor(mark, bool(a.since), floor_ms, floor_day)
    prior = int(mark.get("watermark") or 0)
    lower = floor_ms if a.since else (max(floor_ms, prior - OVERLAP_MS) if prior else floor_ms)
    counts, last, seen, rejected, watermark = proxy_events(db, path, lower, True, a.opencode_db)
    fill_projects(db, session_dirs(a.opencode_db))
    write_cursor(db, "opencode", path, {"schema_version": SCHEMA_VERSION,
                                        "watermark": watermark, "since_floor": floor_day,
                                        "pending_ids": []})
    return counts, last, seen, rejected, 1 if prior else 0, True


# --------------------------------------------------------------------------- quota

def poll_projection():
    """usage_polls projection: ids, coverage flag and json_extract of the three windows only."""
    parts = ["id", "backend", "polled_at", "ok", "json_valid(windows)"]
    for key, _window in PROXY_WINDOWS:
        parts += [
            f"CASE WHEN json_valid(windows) THEN json_type(windows, '$.{key}') END",
            f"CASE WHEN NOT json_valid(windows) THEN NULL"
            f" WHEN json_type(windows, '$.{key}.usedPct') IN ('true','false') THEN NULL"
            f" ELSE json_extract(windows, '$.{key}.usedPct') END",
            f"CASE WHEN json_valid(windows) THEN json_extract(windows, '$.{key}.resetsAt') END",
            f"CASE WHEN NOT json_valid(windows) THEN NULL"
            f" WHEN json_type(windows, '$.{key}.capUsd') IN ('true','false') THEN NULL"
            f" ELSE json_extract(windows, '$.{key}.capUsd') END",
        ]
    return ", ".join(parts)


POLL_QUERY = (f"SELECT {poll_projection()} FROM usage_polls"
              " WHERE backend IN (?,?) AND polled_at >= ? ORDER BY backend, polled_at, id")


def quota_proxy_sync(db, a, floor_ms, floor_day):
    """Read only usage_polls coverage rows from the proxy; failed polls never become samples."""
    path = a.proxy
    if not os.path.isfile(path):
        raise MissingSource()
    columns = table_columns(path, "usage_polls")
    if not columns:
        raise MissingSource()  # a proxy that has not published polls yet is unavailable, not broken
    if not {"id", "backend", "polled_at", "ok", "windows"} <= set(columns):
        raise BadSource()
    mark = cursor_mark(db, "proxy-polls", path) or {}
    floor_ms, floor_day = resume_floor(mark, bool(a.since), floor_ms, floor_day)
    prior = int(mark.get("watermark") or 0)
    lower = floor_ms if a.since else (max(floor_ms, prior - OVERLAP_MS) if prior else floor_ms)
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            rows = con.execute(POLL_QUERY, ("go", "cc", iso_utc(lower))).fetchall()
        finally:
            con.close()
    except sqlite3.Error:
        raise BadSource()
    counts = {"inserted": 0, "updated": 0, "unchanged": 0}
    seen = rejected = 0
    last = None
    watermark = max(prior, 0)
    for r in rows:
        try:
            ts = iso_utc(r[2])
            moment = parse_ts(ts)
        except (ValueError, TypeError, OverflowError, OSError):
            rejected += 1
            continue
        seen += 1
        if last is None or moment > parse_ts(last):
            last = ts
        watermark = max(watermark, int(moment.timestamp() * 1000))
        if r[3] != 1:
            continue  # a failed poll is coverage only
        if not r[4]:
            rejected += 1
            continue
        subscription = BACKENDS.get(r[1])
        if subscription is None:
            rejected += 1
            continue
        for i, (_key, window) in enumerate(PROXY_WINDOWS):
            base = 5 + 4 * i
            if r[base] is None:
                continue
            if not quota_pct(r[base + 1]):
                rejected += 1
                continue
            counts[put_quota(db, source="proxy-polls", subscription=subscription, window=window,
                             ts=ts, used_pct=float(r[base + 1]),
                             resets_at=quota_reset(r[base + 2]),
                             cap_usd=float(r[base + 3]) if quota_usd(r[base + 3]) else None)] += 1
    write_cursor(db, "proxy-polls", path, {"schema_version": SCHEMA_VERSION,
                                           "watermark": watermark, "since_floor": floor_day})
    return counts, last, seen, rejected, 1 if prior else 0, True


def codex_quota_events(path, floor_ms):
    """Rate-limit snapshots are independent of token acceptance: info may be null."""
    events, rejected, seen, last = [], 0, 0, None
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f):
            try:
                d = json.loads(line)
            except ValueError:
                rejected += 1
                continue
            if not isinstance(d, dict) or not isinstance(d.get("payload"), dict):
                rejected += 1
                continue
            limits = d["payload"].get("rate_limits")
            if not isinstance(limits, dict):
                continue
            try:
                ts = iso_utc(d["timestamp"])
            except (KeyError, ValueError, TypeError, OverflowError, OSError):
                rejected += 1
                continue
            if epoch_ms(ts) < floor_ms:
                continue
            if last is None or parse_ts(ts) > parse_ts(last):
                last = ts
            for slot in ("primary", "secondary"):
                sample = limits.get(slot)
                if not isinstance(sample, dict):
                    continue
                seen += 1
                minutes = sample.get("window_minutes")
                window = (CODEX_WINDOWS.get(minutes)
                          if isinstance(minutes, (int, float)) and not isinstance(minutes, bool) else None)
                if window is None:
                    continue  # unmapped window lengths are skipped, never guessed
                if not quota_pct(sample.get("used_percent")):
                    rejected += 1
                    continue
                events.append(dict(source="codex-limits", subscription="openai", window=window, ts=ts,
                                   used_pct=float(sample["used_percent"]),
                                   resets_at=quota_reset(sample.get("resets_at"), epoch=True),
                                   cap_usd=None, key=f"{window}:{ts}", _order=(path, n, slot)))
    return events, rejected, seen, last


def statusline_files(root):
    return sorted(p for p in glob.glob(os.path.join(root, "**", "*"), recursive=True) if os.path.isfile(p))


def statusline_reset(mtime, text):
    """mtime + a `[Nd] [Nh] [Nm]` countdown + its smallest shown unit, as an ISO time; None without a countdown.

    The renderer truncates the countdown and renders before mtime, so the real reset is earlier than
    mtime + countdown + unit. Adding the unit keeps the estimate at or after the real reset: an estimate
    never ends a window early (a premature rollover would mark a full window as empty)."""
    if not text:
        return None
    units = {"d": 86400, "h": 3600, "m": 60}
    parts = re.findall(r"([0-9]+)([dhm])", text)
    if not parts:
        return None
    # The renderer shows minutes, or hours, below a day and omits a zero hour after days ("1d" = 24h-25h), so
    # the truncation is under 1 m with minutes shown and under 1 h otherwise.
    secs = sum(int(n) * units[u] for n, u in parts) + (60 if any(u == "m" for _, u in parts) else 3600)
    return iso_utc(mtime + timedelta(seconds=secs))


def statusline_sync(db, a, floor_ms, floor_day):
    """READ the last rendered statusline line per file; nothing is ever written under the root."""
    root = a.statusline_root
    if not os.path.isdir(root):
        raise MissingSource()
    samples, seen, rejected, last, ok = {}, 0, 0, None, True
    for path in statusline_files(root):
        try:
            st = os.stat(path)
            with open(path, encoding="utf-8", errors="replace") as f:
                lines = [line.strip() for line in f if line.strip()]
        except OSError:
            ok = False
            continue
        if not lines:
            continue
        seen += 1
        m = STATUSLINE_LINE.match(lines[-1])
        if not m or not (0 <= int(m["session"]) <= 100 and 0 <= int(m["week"]) <= 100):
            rejected += 1
            continue
        try:
            ts = iso_utc(datetime.fromtimestamp(st.st_mtime, timezone.utc))
        except (ValueError, TypeError, OverflowError, OSError):
            rejected += 1
            continue
        if last is None or parse_ts(ts) > parse_ts(last):
            last = ts
        mtime = parse_ts(ts)
        for window, pct, reset in (("5h", int(m["session"]), m["session_reset"]), ("7d", int(m["week"]), m["week_reset"])):
            key = (window, ts)
            if key not in samples or pct > samples[key]["used_pct"]:
                try:
                    resets_at = statusline_reset(mtime, reset)
                except (OverflowError, ValueError):
                    resets_at = None
                samples[key] = dict(source="claude-statusline", subscription="claude", window=window,
                                    ts=ts, used_pct=float(pct), resets_at=resets_at, cap_usd=None)
    counts = {"inserted": 0, "updated": 0, "unchanged": 0}
    for key in sorted(samples):
        counts[put_quota(db, **samples[key])] += 1
    return counts, last, seen, rejected, 0, ok


AGY_TIMEOUT_S = 60
AGY_ARGV_TAIL = ["-p", "/usage", "--output-format", "json"]
AGY_SUBSCRIPTIONS = {"gemini-": "antigravity", "3p-": "antigravity-3p"}
AGY_WINDOWS = {"5h": "5h", "weekly": "7d"}
AGY_UNUSED_RESET = "1970-01-02T00:00:00Z"  # an unused bucket reports the 1970 epoch


def quota_fraction(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value) and 0 <= value <= 1
    except OverflowError:  # a huge JSON integer
        return False


def agy_buckets(doc):
    """The bucket list of an `agy /usage` document; any other shape is a bad source."""
    if not isinstance(doc, dict) or doc.get("status") != "SUCCESS":
        raise BadSource()
    try:
        groups = doc["command"]["data"]["groups"]
        if not isinstance(groups, list) or not all(isinstance(g, dict) and isinstance(g.get("buckets"), list)
                                                   and g["buckets"] for g in groups) or not groups:
            raise BadSource()
        return [b for g in groups for b in g["buckets"]]
    except (KeyError, TypeError):
        raise BadSource()


def agy_sync(db, a, floor_ms, floor_day):
    """Run `agy /usage` (zero token cost) and store one quota row per known bucket."""
    # run the file that was checked, never a PATH lookup; join, not abspath: abspath folds "link/.." lexically
    path = a.agy if os.path.isabs(a.agy) else os.path.join(os.getcwd(), a.agy)
    if not (os.path.isfile(path) and os.access(path, os.X_OK)):
        raise MissingSource()
    try:
        proc = subprocess.run([path, *AGY_ARGV_TAIL], capture_output=True, stdin=subprocess.DEVNULL,
                              timeout=AGY_TIMEOUT_S, check=False)
        if proc.returncode != 0:
            raise BadSource()
        buckets = agy_buckets(json.loads(proc.stdout))
    except (subprocess.SubprocessError, OSError, ValueError):
        raise BadSource()
    ts, rejected, rows, seen = now_iso(), 0, {}, {}
    unused = parse_ts(AGY_UNUSED_RESET)
    for bucket in buckets:
        if not isinstance(bucket, dict):
            rejected += 1
            continue
        bid, window, fraction = bucket.get("id"), bucket.get("window"), bucket.get("remaining_fraction")
        subscription = next((sub for prefix, sub in AGY_SUBSCRIPTIONS.items()
                             if isinstance(bid, str) and bid.startswith(prefix)), None)
        if (subscription is None or not isinstance(window, str) or window not in AGY_WINDOWS
                or not quota_fraction(fraction)):
            rejected += 1
            continue
        reset = quota_reset(bucket.get("reset_time"))
        if reset is not None and parse_ts(reset) <= unused:
            reset = None
        seen[(subscription, AGY_WINDOWS[window])] = seen.get((subscription, AGY_WINDOWS[window]), 0) + 1
        rows[(subscription, AGY_WINDOWS[window])] = dict(
            source="antigravity-usage", subscription=subscription, window=AGY_WINDOWS[window], ts=ts,
            used_pct=round((1 - fraction) * 100, 2), resets_at=reset, cap_usd=None)
    for key, n in seen.items():
        if n > 1:  # two or more buckets for one window: store none, reject each
            del rows[key]
            rejected += n
    counts = {"inserted": 0, "updated": 0, "unchanged": 0}
    for key in sorted(rows):
        counts[put_quota(db, **rows[key])] += 1
    return counts, ts, len(buckets), rejected, 0, True


V2_PROJECTED = """SELECT id, session_id, time_created,
  json_extract(data, '$.model.id'), json_extract(data, '$.model.providerID'),
  json_extract(data, '$.agent'), CASE WHEN json_type(data, '$.tokens.input') IN ('true','false') THEN -1
  ELSE json_extract(data, '$.tokens.input') END,
  CASE WHEN json_type(data, '$.tokens.output') IN ('true','false') THEN -1
  ELSE json_extract(data, '$.tokens.output') END, CASE WHEN json_type(data, '$.tokens.cache.read') IN ('true','false') THEN -1
  ELSE json_extract(data, '$.tokens.cache.read') END,
  CASE WHEN json_type(data, '$.tokens.cache.write') IN ('true','false') THEN -1
  ELSE json_extract(data, '$.tokens.cache.write') END, json_extract(data, '$.cost'),
  json_extract(data, '$.time.completed') FROM session_message"""
V2_QUERY = V2_PROJECTED + " WHERE type='assistant' AND json_valid(data) AND time_created >= ? ORDER BY time_created, id"
V2_SINGLE = V2_PROJECTED + " WHERE id=? AND type='assistant' AND json_valid(data)"
V2_BAD = "SELECT count(*) FROM session_message WHERE type='assistant' AND time_created >= ? AND NOT json_valid(data)"


def v2_verdict(row, dirs):
    mid, session, created, model, provider, agent, inp, out, cr, cw, cost, completed = row
    if provider == "opencode-go":
        return "skip", None  # proxy is authoritative for go and cc
    if provider not in V2_PROVIDERS:
        return "reject", None
    if not isinstance(created, (int, float)) or isinstance(created, bool):
        return "reject", None
    try:
        ts = iso_utc(int(created))
    except (ValueError, TypeError, OverflowError, OSError):
        return "reject", None
    if completed is None:
        return "pending", None
    if inp is None or out is None or any(not valid_count(v) for v in (inp, out, cr, cw)):
        return "reject", None
    ev = dict(source="opencode-v2", key=str(mid), ts=ts,
              subscription=V2_PROVIDERS[provider], tier=None, kind="usage", session=session, model=model,
              project=dirs.get(session), stage=None, calls=1, input=int(inp), output=int(out),
              cache_read=int(cr or 0), cache_write=int(cw or 0), agent=agent,
              cost_usd=float(cost) if isinstance(cost, (int, float)) and not isinstance(cost, bool) else None)
    return ("ok" if completed is not None else "pending"), ev


def v2_sync(db, a, floor_ms, floor_day):
    path = a.opencode_db
    if not os.path.isfile(path):
        raise MissingSource()
    if not {"id", "session_id", "type", "time_created", "data"} <= set(table_columns(path, "session_message")):
        raise BadSource()
    mark = cursor_mark(db, "opencode-v2", path) or {}
    floor_ms, floor_day = resume_floor(mark, bool(a.since), floor_ms, floor_day)
    prior = int(mark.get("watermark") or 0)
    old_pending = [str(i) for i in (mark.get("pending_ids") or [])]
    lower = floor_ms if a.since else (max(floor_ms, prior - OVERLAP_MS) if prior else floor_ms)
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            dirs = session_dirs_conn(con)
            bad = con.execute(V2_BAD, (lower,)).fetchone()[0]
            rows = con.execute(V2_QUERY, (lower,)).fetchall()
            singles = {str(pid): con.execute(V2_SINGLE, (pid,)).fetchone() for pid in old_pending}
        finally:
            con.close()
    except sqlite3.Error:
        raise BadSource()
    fill_projects(db, dirs)
    counts = {"inserted": 0, "updated": 0, "unchanged": 0}
    seen = len(rows) + bad
    rejected = bad
    last = None
    watermark = max(prior, 0)
    verdicts, pending = {}, set()
    for row in rows:
        verdict, ev = v2_verdict(row, dirs)
        try:
            moment = iso_utc(int(row[2]))
        except (ValueError, TypeError, OverflowError, OSError):
            moment = None
        if moment is not None and isinstance(row[2], (int, float)) and not isinstance(row[2], bool):
            watermark = max(watermark, int(row[2]))
            if last is None or parse_ts(moment) > parse_ts(last):
                last = moment
        verdicts[str(row[0])] = verdict
        if verdict == "skip":
            continue
        if verdict == "reject":
            rejected += 1
            continue
        if verdict == "pending":
            pending.add(str(row[0]))
            continue
        counts[put(db, **ev)] += 1
    for pid in sorted(set(old_pending) | pending):
        if verdicts.get(pid) == "pending":
            continue
        if pid in verdicts:
            continue  # already counted by the bounded query
        row = singles.get(pid)
        if row is None:
            seen += 1
            rejected += 1
            continue  # deleted/missing pending is unavailable, never fabricated
        seen += 1
        verdict, ev = v2_verdict(row, dirs)
        if verdict == "ok":
            counts[put(db, **ev)] += 1
            if isinstance(row[2], (int, float)) and not isinstance(row[2], bool):
                watermark = max(watermark, int(row[2]))
        elif verdict == "pending":
            pending.add(pid)
        elif verdict == "reject":
            rejected += 1
    write_cursor(db, "opencode-v2", path, {"schema_version": SCHEMA_VERSION,
                                           "watermark": watermark, "since_floor": floor_day,
                                           "pending_ids": sorted(pending)})
    return counts, last, seen, rejected, 1 if prior else 0, True


def run_source(db, name, fn, a, floor_ms, floor_day):
    previous = cursor_mark(db, name, "") or {}
    res = {"source": name, "status": "ok", "inserted": 0, "updated": 0, "unchanged": 0,
           "last_seen": previous.get("last_seen") or "", "rejected": 0}
    rows_seen = rejected = 0
    try:
        counts, last, rows_seen, rejected, skipped, ok = fn(db, a, floor_ms, floor_day)
        db.commit()
        res.update(counts)
        if last:
            res["last_seen"] = max(filter(None, (last, res["last_seen"])), key=parse_ts)
        busy = rows_seen or skipped or any(counts.values())
        res["status"] = "error" if not ok else ("ok" if busy else "empty")
    except MissingSource:
        db.rollback()
        res["status"] = "missing"
    except BadSource:
        db.rollback()
        res["status"] = "error"
        print(f"usage_ledger: sync {name}: error", file=sys.stderr)
    except sqlite3.Error:
        db.rollback()
        res["status"] = "error"
        print(f"usage_ledger: sync {name}: error", file=sys.stderr)
    res["rejected"] = rejected
    try:
        write_status(db, name, res["status"], rows_seen, rejected, res["last_seen"] or None)
        db.commit()
    except sqlite3.Error:
        db.rollback()
        res["status"] = "error"
    return res


def sync(db, a):
    floor_ms, floor_day = since_floor(a.since)
    results = [run_source(db, name, fn, a, floor_ms, floor_day) for name, fn in (
        ("claude", lambda d, x, f, day: jsonl_sync(d, "claude", x.claude_root, bool(x.since), f, day,
                                                   claude_events)),
        ("codex", lambda d, x, f, day: jsonl_sync(d, "codex", x.codex_root, bool(x.since), f, day,
                                                  codex_events)),
        ("opencode", proxy_sync),
        ("opencode-v2", v2_sync),
        ("proxy-polls", quota_proxy_sync),
        ("codex-limits", lambda d, x, f, day: jsonl_sync(d, "codex-limits", x.codex_root, bool(x.since),
                                                         f, day, codex_quota_events, put_quota)),
        ("claude-statusline", statusline_sync),
        ("antigravity-usage", agy_sync),
    )]
    if a.json_out:
        print(json.dumps({"schema_version": SCHEMA_VERSION,
                          "sources": [{c: r[c] for c in JSON_COLS} for r in results]}))
    else:
        print("\t".join(TSV_COLS))
        for r in results:
            print("\t".join("" if r[c] is None else str(r[c]) for c in TSV_COLS))
    return 3 if any(r["status"] == "error" for r in results) else 0


# --------------------------------------------------------------------------- legacy commands

def ingest_claude(db, a):
    events = []
    for path in jsonl_files(a.root):
        try:
            found, _, _, _ = claude_events(path, -1)
        except OSError:
            continue
        for ev in found:
            ev["tier"] = a.tier
            events.append(ev)
    for ev in resolve(events):
        put(db, **ev)


def ingest_codex(db, a):
    events = []
    for path in jsonl_files(a.root):
        try:
            found, _, _, _ = codex_events(path, -1)
        except OSError:
            continue
        for ev in found:
            ev["tier"] = a.tier
            events.append(ev)
    for ev in resolve(events):
        put(db, **ev)


def ingest_opencode(db, a):
    if not os.path.isfile(a.proxy):
        die("proxy database not found")
    proxy_events(db, a.proxy, -1, False, a.opencode_db)


def record(db, a):
    put(db, source="manual", key=str(uuid.uuid4()),
        ts=a.ts or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        subscription=a.subscription, tier=a.tier, kind=a.kind, session=a.session, model=a.model,
        project=a.project, stage=a.stage, calls=a.calls, input=a.input, output=a.output)


def die(msg):
    print(f"usage_ledger: {msg}", file=sys.stderr)
    sys.exit(3)


QUOTA_WINDOWS = ("5h", "7d", "month")


QUOTA_MAX_AGE_HOURS = 24 * 366  # bounds timedelta(hours=...) well inside its range


def finite_number(v):
    try:
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    except OverflowError:  # a huge JSON integer
        return False


def validate_quota_thresholds(qt):
    if not isinstance(qt, dict):
        raise ValueError("quota_thresholds must be an object")
    for sub, windows in qt.items():
        if sub.startswith("_"):
            continue
        if not isinstance(windows, dict):
            raise ValueError(f"{sub}: windows must be an object")
        for window, t in windows.items():
            if window not in QUOTA_WINDOWS or not isinstance(t, dict):
                raise ValueError(f"{sub}: window must be one of {QUOTA_WINDOWS}")
            d, k, h = (t.get(x) for x in ("downgrade_at", "skip_tier3_at", "max_age_hours"))
            if not all(finite_number(v) for v in (d, k, h)):
                raise ValueError(f"{sub} {window}: downgrade_at, skip_tier3_at, max_age_hours must be finite numbers")
            if not 0 < d <= k <= 100 or not 0 < h <= QUOTA_MAX_AGE_HOURS:
                raise ValueError(f"{sub} {window}: need 0 < downgrade_at <= skip_tier3_at <= 100 "
                                 f"and 0 < max_age_hours <= {QUOTA_MAX_AGE_HOURS}")


def load_config(path):
    if not path:
        return {}
    try:
        with open(path) as f:
            cfg = json.load(f)
        for sub, t in cfg.get("thresholds", {}).items():
            if t["unit"] not in ("tokens", "calls") or t["limit"] <= 0 or t["window_hours"] <= 0:
                raise ValueError(f"{sub}: unit must be tokens|calls; limit and window_hours must be positive")
            if not 0 < t["downgrade_at"] <= t["skip_tier3_at"] <= 1:
                raise ValueError(f"{sub}: need 0 < downgrade_at <= skip_tier3_at <= 1")
        validate_quota_thresholds(cfg.get("quota_thresholds", {}))
    except (OSError, ValueError, KeyError, TypeError) as e:
        die(f"bad config {path}: {e!r}")
    return cfg


def load_rows(db, cfg, window_hours=5):
    rows = [dict(zip(COLS, r)) for r in db.execute(f"SELECT {','.join(COLS)} FROM usage ORDER BY ts")]
    start = None  # Claude plan-limit window: opens at the first request after the previous one closed
    for r in rows:
        if not r["tier"]:  # explicit tier wins; else first matching tier_map entry
            r["tier"] = next((m["tier"] for m in cfg.get("tier_map", []) if all(
                (r[k] or "").startswith(v) if k == "project" else r[k] == v for k, v in m.items() if k != "tier")),
                "unattributed")
        if r["subscription"] == "claude":
            if start is None or parse_ts(r["ts"]) >= start + timedelta(hours=window_hours):
                start = parse_ts(r["ts"])
            r["window"] = (start, start + timedelta(hours=window_hours))
    return rows


def report(db, a):
    tz = _tz()  # local days, as in rollup
    loaded = [dict(r, day=parse_ts(r["ts"]).astimezone(tz).date().isoformat())
              for r in load_rows(db, load_config(a.config), a.window_hours)]
    rows = [r for r in loaded
            if r["day"].startswith(a.day or "") and (r["project"] or "").startswith(a.project or "")
            and (not a.stage or r["stage"] == a.stage or (r["source"] == "opencode" and r["agent"] == a.stage))]
    days, windows = {}, {}
    for r in rows:
        t = days.setdefault((r["day"], r["subscription"], r["tier"]), [0] * 5)
        for i, v in enumerate((r["calls"], r["input"], r["output"], r["cache_read"], r["cache_write"])):
            t[i] += v
        if "window" in r:
            windows[(r["session"], *r["window"])] = windows.get((r["session"], *r["window"]), 0) + r["input"] + r["output"]
    for k, v in sorted(days.items()):
        print("\t".join(map(str, (*k, *v))))
    for (session, s, e), tokens in sorted(windows.items(), key=lambda x: (x[0][1], str(x[0][0]))):
        print("\t".join(("window", str(session), s.isoformat(), e.isoformat(), str(tokens))))


def quota_state(pct, t):
    return 2 if pct >= t["skip_tier3_at"] else 1 if pct >= t["downgrade_at"] else 0


def latest_sample(db, sub, window, now):
    """Newest quota sample with ts <= now as (when, ts, used_pct, resets_at), or None."""
    samples = []
    for ts, pct, resets in db.execute("SELECT ts, used_pct, resets_at FROM quota WHERE subscription=? AND window=?",
                                      (sub, window)):
        try:  # parsed, not string-compared: ts formats differ; an unparseable row is skipped
            when = parse_ts(ts)
        except (ValueError, TypeError, OverflowError, OSError):
            continue
        if when <= now:
            samples.append((when, ts, pct, resets))
    return max(samples, key=lambda x: x[:3]) if samples else None


def check(db, a):
    cfg = load_config(a.config)
    now = parse_ts(a.now) if a.now else datetime.now(timezone.utc)
    rows, worst = load_rows(db, cfg), 0
    for sub, t in sorted(cfg.get("thresholds", {}).items()):
        since = now - timedelta(hours=t["window_hours"])
        used = sum(r["calls"] if t["unit"] == "calls" else r["input"] + r["output"]
                   for r in rows if r["subscription"] == sub and since < parse_ts(r["ts"]) <= now)
        frac = used / t["limit"]
        state = 2 if frac >= t["skip_tier3_at"] else 1 if frac >= t["downgrade_at"] else 0
        worst = max(worst, state)
        print(f"{sub}\t{STATES[state]}\t{used}/{t['limit']} {t['unit']} in {t['window_hours']}h")
    for sub, windows in sorted(cfg.get("quota_thresholds", {}).items()):
        if sub.startswith("_"):
            continue
        for window, t in sorted(windows.items()):
            latest = latest_sample(db, sub, window, now)
            if not latest or now - latest[0] > timedelta(hours=t["max_age_hours"]):
                print(f"{sub}\t{window}\tunknown\tno recent sample")
                continue
            ts = latest[1]
            pct, state = window_state(db, sub, window, t, now)
            worst = max(worst, state)
            print(f"{sub}\t{window}\t{STATES[state]}\t{pct:.15g}% (sample {ts})")
    return worst


# --------------------------------------------------------------------------- route

OPENCODE_POOLS = ("opencode", "opencode-go", "opencode-cc")  # joined, or one for each subscription
ROUTE_POOLS = (*OPENCODE_POOLS, "codex", "claude", "antigravity", "antigravity-claude")  # the pools a route config may name
ROUTE_TASKS = {"question": ("opencode", "codex", "claude"),
               "plan": ("antigravity", "codex", "antigravity-claude", "claude"),
               "implement": ("antigravity", "claude", "opencode"), "advise": ("antigravity-claude", "claude")}
ANTIGRAVITY_TASKS = ("plan", "implement")  # antigravity is legal only here; codex never implements
ANTIGRAVITY_CLAUDE_TASKS = ("plan", "advise")  # antigravity-claude is legal only here
ADVISE_POOLS = ("antigravity-claude", "claude")  # advisor-ladder step 1 is Opus only; Codex is step 2
INDEPENDENT_PLAN_POOLS = ("antigravity", "codex")  # Q189: other model families than the Claude Tier 2
WINDOW_HOURS = {"5h": 5, "7d": 168, "month": 720}  # fixed window lengths for the pace term (Q188 A3)
PACE_RANK = {"expiring": 0, "steady": 1, "rest": 2}
SAME_CYCLE = timedelta(hours=2)  # resets_at values this close belong to one window cycle
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def in_peak(cfg, now):
    """True when `now` (UTC) falls in a configured peak range on a configured weekday."""
    peak = cfg.get("peak_hours") or {}
    if WEEKDAYS[now.weekday()] not in peak.get("days", ()):
        return False
    minute = now.hour * 60 + now.minute
    for rng in peak.get("utc", ()):
        (h1, m1), (h2, m2) = (map(int, part.split(":")) for part in rng.split("-"))
        if h1 * 60 + m1 <= minute < h2 * 60 + m2:
            return True
    return False


def window_state(db, sub, window, t, now):
    """(used_pct, state) for one window, or None when unknown (no sample, or sample older than max_age_hours)."""
    latest = latest_sample(db, sub, window, now)
    if not latest or now - latest[0] > timedelta(hours=t["max_age_hours"]):
        return None
    _, _, pct, resets = latest
    try:
        if resets is not None and parse_ts(resets) <= now:  # fresh sample, window has reset since
            return 0, 0
    except (ValueError, TypeError, OverflowError, OSError):
        pass
    return pct, quota_state(pct, t)


def subscription_state(db, cfg, sub, now):
    """(headroom, state) when every configured window is known, else None."""
    windows = cfg.get("quota_thresholds", {}).get(sub)
    states = [window_state(db, sub, w, t, now) for w, t in (windows or {}).items()]
    if not states or None in states:
        return None
    return 100 - max(u for u, _ in states), max(st for _, st in states)


def long_window_surplus(db, cfg, sub, now):
    """(surplus, hours_left) from a member's long window only; None when any input is unknown."""
    window = (cfg.get("long_window") or {}).get(sub)
    t = (cfg.get("quota_thresholds", {}).get(sub) or {}).get(window)
    latest = latest_sample(db, sub, window, now) if t else None
    if not latest or now - latest[0] > timedelta(hours=t["max_age_hours"]) or not latest[3]:
        return None
    try:
        hours_left = (parse_ts(latest[3]) - now).total_seconds() / 3600
    except (ValueError, TypeError, OverflowError, OSError):
        return None
    if hours_left <= 0:
        return None
    old = None
    for ts, pct, resets in db.execute("SELECT ts, used_pct, resets_at FROM quota WHERE subscription=? AND window=?",
                                      (sub, window)):
        try:
            when, reset = parse_ts(ts), parse_ts(resets)
        except (ValueError, TypeError, OverflowError, OSError):
            continue
        if now - timedelta(hours=24) <= when <= now and abs(reset - parse_ts(latest[3])) <= SAME_CYCLE \
                and (old is None or when < old[0]):
            old = (when, pct)
    gap = (latest[0] - old[0]).total_seconds() / 3600 if old else 0
    if gap < 2:
        return None, hours_left  # the reset is known; the burn is not
    headroom = 100 - latest[2]  # surplus lies in [0, headroom]: a falling use cannot add quota
    return min(headroom, max(0.0, headroom - (latest[2] - old[1]) / gap * hours_left)), hours_left


def long_window_pace(db, cfg, sub, now):
    """(projected, over_pace) from the newest long-window sample itself; None when the pace is unknown.

    projected = used_pct * window_hours / max(window_hours - hours_left, min_elapsed_hours), with hours_left
    taken at the sample time, so the projection changes only with a new sample: the use at the reset if the
    pace so far holds. A reset padded past the window (hours_left > window_hours) meets the floor.
    Over pace: projected > the window's skip_tier3_at. Unknown: no sample, an expired sample, no or an
    unparseable resets_at, or a reset that has elapsed.
    """
    window = (cfg.get("long_window") or {}).get(sub)
    t = (cfg.get("quota_thresholds", {}).get(sub) or {}).get(window)
    latest = latest_sample(db, sub, window, now) if t and window in WINDOW_HOURS else None
    if not latest or now - latest[0] > timedelta(hours=t["max_age_hours"]):
        return None
    try:
        reset = parse_ts(latest[3]) if latest[3] else None
    except (ValueError, TypeError, OverflowError, OSError):
        return None
    if latest[2] == 0 and (reset is None or reset <= parse_ts(AGY_UNUSED_RESET)):
        return 0, False  # an unused bucket (Q189): pace known, projected 0
    if reset is None or reset <= now:
        return None
    span, left_at_sample = WINDOW_HOURS[window], (reset - latest[0]).total_seconds() / 3600
    projected = latest[2] * span / max(span - left_at_sample, cfg.get("min_elapsed_hours", 12))
    return projected, projected > t["skip_tier3_at"]


def route_pool(db, cfg, pool, spec, now):
    """Route row for one pool. pace_class (Q188): `expiring` = the Q187 surplus tests, pace known, not over pace,
    projected <= 100 and every window of every eligible member at state 0; `steady` = pace known, not over pace, every window of every eligible member at state 0;
    `rest` = the others. Mixed members take the worst member: any unknown pace is unknown, any over pace is over."""
    row = {"eligible": False, "headroom": None, "reason": None, "expiring": False, "surplus": None,
           "hours_left": None, "projected": None, "over_pace": None, "pace_class": None}
    if pool in OPENCODE_POOLS and in_peak(cfg, now):
        return {**row, "reason": "peak hours"}
    members = {m: subscription_state(db, cfg, m, now) for m in spec["members"]}
    ok = {m: v for m, v in members.items() if v and v[1] < 2}
    if not ok:
        why = ", ".join(f"{m} {'unknown' if v is None else STATES[v[1]]}" for m, v in members.items())
        return {**row, "reason": f"no eligible member ({why})"}
    paces = [long_window_pace(db, cfg, m, now) for m in ok]
    projected, over = (None, None) if None in paces else (max(p for p, _ in paces), any(o for _, o in paces))
    steady = over is False and all(v[1] == 0 for v in ok.values())
    row.update(eligible=True, headroom=min(v[0] for v in ok.values()), reason="ok", projected=projected,
               over_pace=over, pace_class="steady" if steady else "rest")
    longs = [long_window_surplus(db, cfg, m, now) for m in ok]
    if None in longs:
        return row
    row["hours_left"] = max(x[1] for x in longs)
    if any(x[0] is None for x in longs):
        return row
    row["surplus"] = min(x[0] for x in longs)
    hours = cfg.get("use_before_reset_hours") or {}
    if steady and projected <= 100 and all(
            x[1] <= hours.get(cfg["long_window"][m], 0) and x[0] >= cfg.get("min_surplus", 10)
            for m, x in zip(ok, longs)):
        row.update(expiring=True, pace_class="expiring")
    return row


def route(db, a):
    cfg = load_config(a.config)
    now = parse_ts(a.now) if a.now else datetime.now(timezone.utc)
    pools = cfg.get("route_pools")
    if not isinstance(pools, dict) or not all(isinstance(v, dict) and v.get("members") for v in pools.values()):
        die("bad config: route_pools must map pool names to {members: [...]}")
    if set(pools) - set(ROUTE_POOLS):
        die(f"bad config: route_pools allows only {ROUTE_POOLS}, got {sorted(set(pools) - set(ROUTE_POOLS))}")
    if not isinstance(cfg.get("route_tasks", {}), dict):
        die("bad config: route_tasks must map task names to pool lists")
    floor = cfg.get("min_elapsed_hours", 12)
    if not finite_number(floor) or floor <= 0:
        die("bad config: min_elapsed_hours must be a positive finite number")
    tasks = {**ROUTE_TASKS, **cfg.get("route_tasks", {})}
    order = tasks.get(a.task)
    if order is None:
        die(f"unknown task {a.task!r}: use {sorted(tasks)}")
    if not isinstance(order, (list, tuple)) or set(order) - set(ROUTE_POOLS) or (
            "antigravity" in order and a.task not in ANTIGRAVITY_TASKS) or (
            "antigravity-claude" in order and a.task not in ANTIGRAVITY_CLAUDE_TASKS) or (
            "codex" in order and a.task == "implement") or (a.task == "advise" and set(order) - set(ADVISE_POOLS)):
        die(f"bad config: route_tasks.{a.task} must list pools from {ROUTE_POOLS}; "
            f"antigravity only in {ANTIGRAVITY_TASKS}; antigravity-claude only in {ANTIGRAVITY_CLAUDE_TASKS}; "
            f"codex never in implement; advise only {ADVISE_POOLS}")
    rows = [{"pool": pool, **route_pool(db, cfg, pool, pools[pool], now)} for pool in order if pool in pools]
    best = [r for r in rows if r["eligible"]]  # rows are in tie order and sorted() is stable
    ranked = [r["pool"] for r in sorted(best, key=lambda r: (
        PACE_RANK[r["pace_class"]], *((r["hours_left"], -r["surplus"]) if r["expiring"] else (-r["headroom"], 0))))]
    if a.task == "plan":  # owner condition (Q189): an eligible Gemini or Codex drafter ranks before any Claude pool
        ranked = [p for p in ranked if p in INDEPENDENT_PLAN_POOLS] + [p for p in ranked if p not in INDEPENDENT_PLAN_POOLS]
    choice = ranked[0] if ranked else None
    if a.json_out:
        print(json.dumps({"pools": rows, "ranked": ranked, "choice": choice}))
    else:
        f = lambda v: "-" if v is None else f"{v:.15g}"
        for r in rows:
            pace = "-" if r["pace_class"] is None else \
                f"{r['pace_class']}:{'unknown' if r['projected'] is None else format(r['projected'], '.1f')}"
            print(f"{r['pool']}\t{'yes' if r['eligible'] else 'no'}\t{f(r['headroom'])}\t{r['reason']}\t"
                  f"{'yes' if r['expiring'] else 'no'}\t{f(r['surplus'])}\t{f(r['hours_left'])}\t{pace}")
        print(f"ranked {','.join(ranked) or 'none'}")
        print(f"choice {choice or 'none'}")
    return 0 if choice else 2


# --------------------------------------------------------------------------- work

WORK_NAME = r"[a-z0-9][a-z0-9-]{0,63}"
WORK_WINDOWS = ("7d", "month")  # a 5h percentage has no meaning for work that takes days
RESET_JITTER = timedelta(minutes=5)  # one period can report resets that differ by seconds
UNDIVIDED = ("antigravity", "antigravity-3p")  # quota only, no token rows: the increase is an upper limit


def work_rows(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='work'").fetchone():
        return []
    cols = ("name", "project", "folders", "size", "started_at", "ended_at", "result", "estimate")
    rows = [dict(zip(cols, r)) for r in db.execute(f"SELECT {','.join(cols)} FROM work ORDER BY started_at, name")]
    return [dict(r, folders=json.loads(r["folders"]), estimate=json.loads(r["estimate"])) for r in rows]


def token_weight(r):
    """Relative load of one row, at the usual price ratios. It only divides a percentage; it is never a result."""
    return r["input"] + 5 * r["output"] + 0.1 * r["cache_read"] + 1.25 * r["cache_write"]


def quota_periods(samples):
    """[(reset, samples)] in time order. Resets that differ by a few minutes are one period."""
    known = [dict(s, when=parse_ts(s["ts"]), reset=parse_ts(s["resets_at"]))
             for s in merge_estimated_resets(samples) if s["resets_at"] is not None]
    periods, previous = [], None
    for s in sorted(known, key=lambda s: s["reset"]):
        if previous is None or s["reset"] - previous > RESET_JITTER:
            periods.append((s["reset"], []))
        periods[-1][1].append(s)
        previous = s["reset"]
    return [(reset, sorted(group, key=lambda s: s["when"])) for reset, group in periods]


def quota_rises(samples):
    """(since, polled, until, points) for each new highest percentage in each quota period.

    `since` is the previous highest value, or the start of the period; `polled` is the previous sample.
    Late, lower samples do not count. What came before the first sample of the ledger is not known."""
    rises, last_reset = [], None
    # an unused subscription can report 0% without a reset time
    unused = [parse_ts(s["ts"]) for s in samples if s["resets_at"] is None and s["used_pct"] == 0]
    seen = list(unused)
    for reset, group in quota_periods(samples):
        first = group[0]["when"]
        before = max((t for t in seen if t < first), default=None)
        if before is None:
            since, highest = first, group[0]["used_pct"]
        else:  # a period starts at the reset of the period before it, or earlier if the provider gives a new one
            starts = [t for t in unused if t < first] + ([last_reset] if last_reset and last_reset < first else [])
            since, highest = max(starts, default=before), 0.0
        polled = since
        for s in group:
            if s["used_pct"] > highest:
                rises.append((since, polled, s["when"], s["used_pct"] - highest))
                since, highest = s["when"], s["used_pct"]
            polled = s["when"]
        seen += [s["when"] for s in group]
        last_reset = reset
    return rises


def work_owners(works, when, folder):
    """The open work with the most exact folder. Two with the same folder at the same time are both owners."""
    best, owners = 0, []
    for w in works:
        if not w["from"] <= when < w["to"]:
            continue
        size = max((len(f) for f in w["folders"] if folder == f or folder.startswith(f.rstrip("/") + "/")), default=0)
        if size and size >= best:
            owners = [w["name"]] + (owners if size == best else [])
            best = size
    return owners


def work_usage(db, works, now):
    """{name: {subscription: {"windows": {window: points}, "shared": bool}}}"""
    works = [dict(w, **{"from": parse_ts(w["started_at"]), "to": parse_ts(w["ended_at"]) if w["ended_at"] else now})
             for w in works]
    out = {w["name"]: {} for w in works}
    if not works:
        return out
    usage, quota = {}, {}
    for r in db.execute(f"SELECT {','.join(COLS)} FROM usage"):
        r = dict(zip(COLS, r))
        r["when"] = parse_ts(r["ts"])
        r["owners"] = work_owners(works, r["when"], r["project"]) if r["project"] else []
        usage.setdefault(r["subscription"], []).append(r)
        for name in r["owners"]:
            entry = out[name].setdefault(r["subscription"], {"windows": {}, "shared": False})
            entry["shared"] |= len(r["owners"]) > 1
    for r in db.execute(f"SELECT {','.join(QUOTA_COLS)} FROM quota"):
        r = dict(zip(QUOTA_COLS, r))
        if r["window"] in WORK_WINDOWS:
            quota.setdefault((r["subscription"], r["window"]), []).append(r)
    for (sub, window), samples in quota.items():
        for entries in out.values():
            if sub in entries:
                entries[sub]["windows"][window] = 0.0
        rows = sorted(usage.get(sub, []), key=lambda r: r["when"])
        times = [r["when"] for r in rows]
        for since, polled, until, points in quota_rises(samples):
            if sub in UNDIVIDED:
                for w in works:
                    if w["from"] < until and polled < w["to"]:
                        entry = out[w["name"]].setdefault(sub, {"windows": {}, "shared": False})
                        entry["windows"][window] = entry["windows"].get(window, 0.0) + points
                continue
            inside = rows[bisect.bisect_right(times, since):bisect.bisect_right(times, until)]
            # the proxy knows the exact load of its rows; one interval never mixes the two measures
            exact = all(r["cost_usd"] is not None for r in inside) and any(r["cost_usd"] for r in inside)
            loads = [r["cost_usd"] if exact else token_weight(r) for r in inside]
            total = sum(loads)
            for r, load in zip(inside, loads):
                for name in r["owners"] if total else ():
                    out[name][sub]["windows"][window] += points * load / total / len(r["owners"])
    return out


def work_estimates(works, usage):
    """{size: {"finished": n, "estimate": {subscription: {window: median points}}}} from work with result `done`."""
    out = {}
    for size in ("small", "medium", "large"):
        done = [usage[w["name"]] for w in works if w["size"] == size and w["result"] == "done"]
        keys = {(sub, window) for u in done for sub, e in u.items() for window in e["windows"]}
        estimate = {}
        for sub, window in sorted(keys):
            values = [u.get(sub, {"windows": {}})["windows"].get(window, 0.0) for u in done]
            estimate.setdefault(sub, {})[window] = round(statistics.median(values), 2)
        out[size] = {"finished": len(done), "estimate": estimate}
    return out


def work_time(a):
    if not a.at:
        return datetime.now(timezone.utc)
    try:
        when = parse_ts(a.at)
    except (ValueError, OverflowError):
        die("bad --at (expected an ISO time)")
    if when > datetime.now(timezone.utc):
        die("--at must not be in the future")
    return when


def work_start(db, a):
    if not re.fullmatch(WORK_NAME, a.name) or not re.fullmatch(WORK_NAME, a.project):
        die("--name and --project allow only lower-case letters, digits and hyphens")
    when, folders = work_time(a), sorted({  # agents record a linked folder by either name
        path(os.path.expanduser(f)) for f in a.folder for path in (os.path.abspath, os.path.realpath)})
    absent = [f for f in folders if not os.path.isdir(f)]
    if absent and not a.at:  # the worktree of past work can be gone
        die(f"folder not found: {absent[0]}")
    works = work_rows(db)
    if any(w["name"] == a.name for w in works):
        die(f"work {a.name} exists")
    size = work_estimates(works, work_usage(db, works, when))[a.size]
    db.execute("INSERT INTO work (name, project, folders, size, started_at, estimate) VALUES (?,?,?,?,?,?)",
               (a.name, a.project, json.dumps(folders), a.size, iso_utc(when), json.dumps(size["estimate"])))
    print(f"started {a.name} ({a.size}); estimate from {size['finished']} finished: {work_text(size['estimate'])}")


def work_end(db, a):
    row = next((w for w in work_rows(db) if w["name"] == a.name), None)
    if row is None or row["ended_at"]:
        die(f"no open work {a.name}")
    when = work_time(a)
    if when <= parse_ts(row["started_at"]):
        die("the end must be after the start")
    db.execute("UPDATE work SET ended_at=?, result=? WHERE name=?", (iso_utc(when), a.result, a.name))
    print(f"ended {a.name} ({a.result})")


def work_text(subs, entries=None):
    parts = []
    for sub, windows in sorted(subs.items()):
        entry = (entries or {}).get(sub, {})
        points = [f"{'at most ' if sub in UNDIVIDED else ''}{'<1' if v < 1 else format(v, '.1f')}% {window}"
                  for window, v in sorted(windows.items())]
        parts.append(f"{sub} {', '.join(points) or 'no quota data'}{' (shared folder)' if entry.get('shared') else ''}")
    return "; ".join(parts) or "none"


def work_list(db, a):
    works = work_rows(db)
    usage = work_usage(db, works, datetime.now(timezone.utc))
    sizes = work_estimates(works, usage)
    if a.project:
        works = [w for w in works if w["project"] == a.project]
    if a.json_out:
        print(json.dumps({"work": [dict(w, usage=usage[w["name"]]) for w in works], "sizes": sizes}))
        return
    for w in works:
        used = {sub: e["windows"] for sub, e in usage[w["name"]].items()}
        print(f"{w['name']}\t{w['project']}\t{w['size']}\t{w['result'] or 'open'}\t"
              f"used: {work_text(used, usage[w['name']])}\testimate: {work_text(w['estimate'])}")
    for size, e in sizes.items():
        print(f"size {size}\t{e['finished']} finished\testimate: {work_text(e['estimate'])}")


# --------------------------------------------------------------------------- rollup

ROLLUP_GROUPS = ("claude", "openai", "opencode-go", "opencode-cc", "google-api",
                 "deepseek", "antigravity", "typesafe")
ROLLUP_WINDOWS = ("5h", "7d", "month")
ROLLUP_TZ = "Europe/London"
ROLLUP_SOURCES = ("claude", "codex", "opencode", "opencode-v2", "proxy-polls",
                  "codex-limits", "claude-statusline", "antigravity-usage")
ROLLUP_COLS = ("row_type date subscription tier calls input output cache_read cache_write "
               "cost_usd cost_observed_calls window sample_count max_used_pct "
               "observed_increase_pct comparable_delta_count source status last_seen "
               "capabilities").split()

ROLLUP_CAPABILITIES = {"claude": ["usage"], "codex": ["usage"], "opencode": ["usage"],
                       "opencode-v2": ["usage"], "proxy-polls": ["quota"],
                       "codex-limits": ["quota"], "claude-statusline": ["quota"],
                       "antigravity-usage": ["quota"]}


def rollup_dates(frm, to):
    """Parse required inclusive local-day bounds; invalid or reversed input exits 2 pre-DB."""
    if any(not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or "") for value in (frm, to)):
        print("usage_ledger: rollup needs --from/--to as YYYY-MM-DD", file=sys.stderr)
        sys.exit(2)
    try:
        first, last = (datetime.strptime(value, "%Y-%m-%d").date() for value in (frm, to))
    except (TypeError, ValueError):
        print("usage_ledger: rollup needs --from/--to as YYYY-MM-DD", file=sys.stderr)
        sys.exit(2)
    if first > last:
        print("usage_ledger: rollup --from must not be after --to", file=sys.stderr)
        sys.exit(2)
    if (last - first).days + 1 > 366:
        print("usage_ledger: rollup span must be at most 366 days", file=sys.stderr)
        sys.exit(2)
    return first, last


def rollup_bounds(day):
    """Local-midnight bounds; constructing each midnight keeps 23h/25h DST days exact."""
    tz = _tz()
    return (datetime.combine(day, datetime.min.time(), tzinfo=tz),
            datetime.combine(day + timedelta(days=1), datetime.min.time(), tzinfo=tz))


def rollup_group(row):
    """Derived subscription group; stored history is never rewritten."""
    sub, source = row["subscription"], row["source"]
    if source == "opencode-v2" and sub == "google":
        return "google-api"
    if source == "manual" and sub == "google":
        return "antigravity" if row["kind"] == "antigravity" else "manual-google"
    return sub


def rollup_tier(row, cfg):
    if row["tier"]:
        return row["tier"]
    for mapping in cfg.get("tier_map", []):
        if all((row[key] or "").startswith(value) if key == "project" else row[key] == value
               for key, value in mapping.items() if key != "tier"):
            return mapping["tier"]
    return "unattributed"


def rollup_totals(rows):
    observed = [r for r in rows if r["cost_usd"] is not None]
    return {"calls": sum(r["calls"] for r in rows),
            "input": sum(r["input"] for r in rows),
            "output": sum(r["output"] for r in rows),
            "cache_read": sum(r["cache_read"] for r in rows),
            "cache_write": sum(r["cache_write"] for r in rows),
            "cost_usd": sum(r["cost_usd"] for r in observed) if observed else None,
            "cost_observed_calls": sum(r["calls"] for r in observed)}


def rollup_usage(rows, labels, cfg):
    buckets = {label: [] for label in labels}
    for row in rows:
        buckets.setdefault(rollup_group(row), []).append(row)
    out = {}
    for label in sorted(buckets):
        group = buckets[label]
        if not group:
            out[label] = {"status": "no_rows", "calls": None, "input": None, "output": None,
                          "cache_read": None, "cache_write": None, "cost_usd": None,
                          "cost_observed_calls": 0, "tiers": []}
            continue
        tiers = {}
        for row in group:
            tiers.setdefault(rollup_tier(row, cfg), []).append(row)
        out[label] = {"status": "ok", **rollup_totals(group), "tiers": [
            {"tier": tier, **rollup_totals(tiers[tier])} for tier in sorted(tiers)]}
    return out


def merge_estimated_resets(samples):
    """Give the Claude samples of one window cycle the same reset.

    The status line shows a truncated countdown, so each sample estimates its own reset time. Estimates at most
    SAME_CYCLE apart are one cycle. The earliest one is the label, because an estimate is never before the real reset.
    Resets that a provider reports exactly do not change."""
    labels, label, previous = {}, None, None
    for reset in sorted({s["resets_at"] for s in samples
                         if s["source"] == "claude-statusline" and s["resets_at"] is not None}, key=parse_ts):
        when = parse_ts(reset)
        if previous is None or when - previous > SAME_CYCLE:
            label = reset
        labels[reset], previous = label, when
    return [dict(s, resets_at=labels.get(s["resets_at"], s["resets_at"]))
            if s["source"] == "claude-statusline" else s for s in samples]


def rollup_quota_entry(samples, start, end, window):
    """Sampled lower bound: deltas only within one non-NULL reset cycle, anchor included."""
    samples = merge_estimated_resets(samples)
    inside = [s for s in samples if start <= parse_ts(s["ts"]) < end]
    by_reset = {}
    for sample in samples:
        if sample["resets_at"] is not None:
            by_reset.setdefault(sample["resets_at"], []).append(sample)
    increase, comparable = 0.0, 0
    for reset in sorted(by_reset):
        ordered = sorted(by_reset[reset], key=lambda s: (parse_ts(s["ts"]), s["source"]))
        # An idle Claude session keeps an old status line, so a lower value is late, not a decrease: use the highest.
        highest = 0.0
        for i, sample in enumerate(ordered):
            if sample["source"] == "claude-statusline":
                highest = max(highest, sample["used_pct"])
                ordered[i] = dict(sample, used_pct=highest)
        before = [s for s in ordered if parse_ts(s["ts"]) < start]
        previous = before[-1] if before else None  # nearest pre-interval anchor
        for sample in (s for s in ordered if start <= parse_ts(s["ts"]) < end):
            if previous is not None:
                increase += max(0.0, sample["used_pct"] - previous["used_pct"])
                comparable += 1
            previous = sample
    peaks = []
    if window == "7d":
        observed = {}
        for sample in inside:
            if sample["resets_at"] is not None:
                observed[sample["resets_at"]] = max(observed.get(sample["resets_at"], -1.0),
                                                    sample["used_pct"])
        peaks = [{"resets_at": reset, "max_used_pct": observed[reset]}
                 for reset in sorted(observed)]
    return {"sample_count": len(inside),
            "max_used_pct": max((s["used_pct"] for s in inside), default=None),
            "observed_increase_pct": increase if comparable else None,
            "comparable_delta_count": comparable,
            "reset_peaks": peaks}


def rollup_quota(quota_rows, labels, start, end):
    out = {}
    for label in sorted(labels):
        own = [s for s in quota_rows if s["subscription"] == label]
        out[label] = {window: rollup_quota_entry(
            [s for s in own if s["window"] == window], start, end, window)
            for window in ROLLUP_WINDOWS}
    return out


def rollup_labels(rows, quota_rows):
    labels = set(ROLLUP_GROUPS)
    labels.update(rollup_group(row) for row in rows)
    labels.update(row["subscription"] for row in quota_rows)
    return sorted(labels)


def rollup_coverage(db):
    out = []
    for source in ROLLUP_SOURCES:
        mark = cursor_mark(db, source, "") or {}
        out.append({"source": source, "status": mark.get("status") or "missing",
                    "last_attempt": mark.get("last_attempt"),
                    "last_seen": mark.get("last_seen"),
                    "rejected": mark.get("rejected"),
                    "capabilities": list(ROLLUP_CAPABILITIES.get(source, []))})
    return out


def rollup_document(db, first, last, cfg):
    rows = [dict(zip(COLS, r)) for r in db.execute(f"SELECT {','.join(COLS)} FROM usage")]
    quota_rows = [dict(zip(QUOTA_COLS, r))
                  for r in db.execute(f"SELECT {','.join(QUOTA_COLS)} FROM quota")]
    labels = rollup_labels(rows, quota_rows)
    start, end = rollup_bounds(first)[0], rollup_bounds(last)[1]
    days = []
    for offset in range((last - first).days + 1):
        day = first + timedelta(days=offset)
        day_start, day_end = rollup_bounds(day)
        days.append({"date": day.isoformat(),
                     "usage": rollup_usage(
                         [r for r in rows if day_start <= parse_ts(r["ts"]) < day_end],
                         labels, cfg),
                     "quota": rollup_quota(quota_rows, labels, day_start, day_end)})
    period = {"from": first.isoformat(), "to": last.isoformat(),
              "label": "baseline week" if len(days) == 7 else None,
              "usage": rollup_usage(
                  [r for r in rows if start <= parse_ts(r["ts"]) < end], labels, cfg),
              "quota": rollup_quota(quota_rows, labels, start, end)}
    return {"schema_version": SCHEMA_VERSION, "timezone": ROLLUP_TZ,
            "from": first.isoformat(), "to": last.isoformat(),
            "days": days, "period": period, "coverage": rollup_coverage(db)}


def rollup_cell(value):
    if value is None:
        return "unknown"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def rollup_row(row_type, date, subscription, tier, usage=None, window=None, quota=None,
               source=None, status=None, last_seen=None, capabilities=None):
    u = usage or {}
    q = quota or {}
    return [row_type, date, subscription, tier, u.get("calls"), u.get("input"), u.get("output"),
            u.get("cache_read"), u.get("cache_write"), u.get("cost_usd"),
            u.get("cost_observed_calls"), window, q.get("sample_count"), q.get("max_used_pct"),
            q.get("observed_increase_pct"), q.get("comparable_delta_count"), source, status,
            last_seen, capabilities]


def rollup_section_rows(date, usage, quota):
    rows = []
    for label in sorted(usage):
        entry = usage[label]
        rows.append(rollup_row("usage", date, label, "", entry, status=entry["status"]))
        rows.extend(rollup_row("usage", date, label, tier["tier"], tier, status="ok")
                    for tier in entry["tiers"])
        for window in ROLLUP_WINDOWS:
            sample = quota[label][window]
            rows.append(rollup_row("quota", date, label, None, window=window, quota=sample,
                                   status="ok" if sample["sample_count"] else "no_rows"))
    return rows


def rollup_tsv(doc):
    print("\t".join(ROLLUP_COLS))
    for day in doc["days"]:
        for row in rollup_section_rows(day["date"], day["usage"], day["quota"]):
            print("\t".join(rollup_cell(value) for value in row))
    for row in rollup_section_rows("period", doc["period"]["usage"], doc["period"]["quota"]):
        print("\t".join(rollup_cell(value) for value in row))
    for coverage in doc["coverage"]:
        print("\t".join(rollup_cell(value) for value in rollup_row(
            "coverage", None, None, None, source=coverage["source"],
            status=coverage["status"], last_seen=coverage["last_seen"],
            capabilities=",".join(coverage["capabilities"]))))


def rollup(db, a):
    doc = rollup_document(db, a.date_from, a.date_to, load_config(a.config))
    if a.json_out:
        print(json.dumps(doc))
    else:
        rollup_tsv(doc)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    home = os.path.expanduser

    def cmd(name, fn, aliases=(), **defaults):
        s = sub.add_parser(name, aliases=aliases)
        s.set_defaults(fn=fn)
        for flag, default in defaults.items():
            s.add_argument("--" + flag.replace("_", "-"), default=default)
        return s

    cmd("ingest-claude", ingest_claude, root=home("~/.claude/projects"), tier=None)
    cmd("ingest-codex", ingest_codex, root=home("~/.codex/sessions"), tier=None)
    cmd("ingest-opencode", ingest_opencode, proxy=home("~/.local/state/opencode-go-proxy/proxy.sqlite"),
        opencode_db=home("~/.local/share/opencode-v2/data/opencode/opencode.db"))
    s = sub.add_parser("sync", help="incrementally ingest claude, codex, proxy and opencode-v2 usage")
    s.set_defaults(fn=sync)
    s.add_argument("--since", default=None,
                   help="bounded replay floor: Europe/London calendar day YYYY-MM-DD (default 14 days ago)")
    s.add_argument("--claude-root", default=home("~/.claude/projects"))
    s.add_argument("--codex-root", default=home("~/.codex/sessions"))
    s.add_argument("--proxy", default=home("~/.local/state/opencode-go-proxy/proxy.sqlite"))
    s.add_argument("--opencode-db", default=home("~/.local/share/opencode-v2/data/opencode/opencode.db"))
    s.add_argument("--statusline-root", default=home("~/.codecast/statusline"),
                   help="Claude statusline READ root: the last rendered line is read, never written")
    s.add_argument("--agy", default=home("~/.local/bin/agy"),
                   help="Antigravity CLI; `agy -p /usage --output-format json` supplies its quota")
    s.add_argument("--json", action="store_true", dest="json_out",
                   help="emit {schema_version:2,sources:[...]} with allow-listed counts only")
    r = cmd("record", record, tier=None, ts=None, kind="usage", session=None, model=None, project=None, stage=None)
    r.add_argument("--subscription", required=True)
    for f, d in (("calls", 1), ("input", 0), ("output", 0)):
        r.add_argument("--" + f, type=int, default=d)
    r = cmd("report", report, config=None, day=None, project=None)
    r.add_argument("--stage", default=None,
                   help="filter stage; proxy-only compatibility alias for agent")
    r.add_argument("--window-hours", type=float, default=5)
    cmd("check", check, aliases=("status",), now=None).add_argument("--config", required=True)
    s = cmd("route", route, now=None)
    s.add_argument("--config", required=True)
    s.add_argument("--task", default="question", help="question (default), plan or implement")
    s.add_argument("--json", action="store_true", dest="json_out")
    work = sub.add_parser("work", help="record pieces of work and show their quota percentage"
                          ).add_subparsers(dest="work_cmd", required=True)
    s = work.add_parser("start", help="record the start of a piece of work")
    s.set_defaults(fn=work_start)
    s.add_argument("--name", required=True, help="unique name, for example the change id")
    s.add_argument("--project", required=True, help="project page name, for example weight-loss-tracker")
    s.add_argument("--folder", required=True, action="append",
                   help="folder where the agents work; repeat it for more than one")
    s.add_argument("--size", required=True, choices=("small", "medium", "large"))
    s.add_argument("--at", default=None, help="ISO time of a past start (default now)")
    s = work.add_parser("end", help="record the end of a piece of work")
    s.set_defaults(fn=work_end)
    s.add_argument("--name", required=True)
    s.add_argument("--result", choices=("done", "dropped"), default="done",
                   help="dropped work does not change the estimates")
    s.add_argument("--at", default=None, help="ISO time of a past end (default now)")
    s = work.add_parser("list", help="show the work, its percentages and the estimate for each size (read only)")
    s.set_defaults(fn=work_list)
    s.add_argument("--project", default=None)
    s.add_argument("--json", action="store_true", dest="json_out")
    s = sub.add_parser("rollup", help="derive usage, quota and coverage for inclusive local days")
    s.set_defaults(fn=rollup)
    s.add_argument("--from", dest="date_from", required=True, help="first local day YYYY-MM-DD")
    s.add_argument("--to", dest="date_to", required=True, help="last local day YYYY-MM-DD")
    s.add_argument("--config", default=None, help="tier_map config; thresholds are not evaluated")
    s.add_argument("--json", action="store_true", dest="json_out")
    a = p.parse_args(argv)
    if a.cmd == "rollup":
        a.date_from, a.date_to = rollup_dates(a.date_from, a.date_to)  # exit 2 before connect()
        try:  # date.max/DST midnights can overflow datetime: fail before any DB work
            rollup_bounds(a.date_from)
            rollup_bounds(a.date_to)
        except (OverflowError, ValueError):
            print("usage_ledger: rollup dates are outside the supported range", file=sys.stderr)
            sys.exit(2)
    try:
        db = connect_read_only() if a.cmd == "route" or a.fn is work_list else connect()
    except LedgerError:
        die("incompatible ledger database")
    try:
        result = a.fn(db, a)
        db.commit()
    except (LedgerError, BadSource):
        db.rollback()
        die("incompatible source database")
    except MissingSource:
        db.rollback()
        die("source not found")
    except sqlite3.Error:
        db.rollback()
        die("ledger operation failed")
    return result or 0


if __name__ == "__main__":
    sys.exit(main())
