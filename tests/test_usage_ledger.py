"""Tests for scripts/usage_ledger.py (spec: criteria S1-S11, docs/specs/multi-tier-orchestration.md section 10).

Every test drives the CLI as production does, with synthetic fixtures only.
Run: python3 -m unittest tests.test_usage_ledger -v
"""

import contextlib
import glob
import importlib.util
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "usage_ledger.py"
SECRET = "SECRET-MESSAGE-CONTENT"
JSON_COLS = ["source", "status", "inserted", "updated", "unchanged", "last_seen", "rejected"]
SYNC_SOURCES = ["claude", "codex", "opencode", "opencode-v2",
                "proxy-polls", "codex-limits", "claude-statusline", "antigravity-usage"]
LEGACY_SCHEMA = """CREATE TABLE usage (
  source TEXT NOT NULL, key TEXT NOT NULL, ts TEXT NOT NULL, subscription TEXT NOT NULL, tier TEXT,
  kind TEXT NOT NULL DEFAULT 'usage', session TEXT, model TEXT, project TEXT, stage TEXT,
  calls INTEGER NOT NULL DEFAULT 1, input INTEGER NOT NULL DEFAULT 0, output INTEGER NOT NULL DEFAULT 0,
  cache_read INTEGER NOT NULL DEFAULT 0, cache_write INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (source, key))"""
LEGACY_COLS = ("source key ts subscription tier kind session model project stage calls "
               "input output cache_read cache_write").split()


def utcnow():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def epoch_ms(dt):
    return int(dt.timestamp() * 1000)


class Case(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="usage-ledger-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.db = self.tmp / "ledger.sqlite"

    def run_proc(self, *args, env=None):
        if args and args[0] == "sync" and "--agy" not in args:  # the real agy must never run in tests
            args = (*args, "--agy", self.tmp / "none-agy")
        e = {**os.environ, "USAGE_LEDGER_DB": str(self.db), **(env or {})}
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, env=e)

    def run_cli(self, *args, expect=0, env=None):
        p = self.run_proc(*args, env=env)
        self.assertEqual(p.returncode, expect, p.stdout + p.stderr)
        return p.stdout

    def sync(self, *extra, expect=0):
        return self.run_cli("sync", "--claude-root", self.tmp / "none-claude",
                            "--codex-root", self.tmp / "none-codex", "--proxy", self.tmp / "none-proxy.sqlite",
                            "--opencode-db", self.tmp / "none-v2.db", "--statusline-root", self.tmp / "statusline",
                            *extra, expect=expect)

    def table(self, out):
        lines = out.splitlines()
        head = lines[0].split("\t")
        return {r[0]: dict(zip(head, r)) for r in (l.split("\t") for l in lines[1:])}

    def marks(self):
        c = sqlite3.connect(self.db)
        c.row_factory = sqlite3.Row
        try:
            return {(r["source"], r["path"]): json.loads(r["mark"]) for r in c.execute("select * from cursor")}
        finally:
            c.close()

    def mark(self, source, path=""):
        return self.marks().get((source, path))

    def rows(self, sql="select * from usage order by ts, key"):
        c = sqlite3.connect(self.db)
        c.row_factory = sqlite3.Row
        try:
            return [dict(r) for r in c.execute(sql)]
        finally:
            c.close()

    def write_jsonl(self, path, objs):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(o) + "\n" for o in objs))

    def record(self, sub, tier, ts, calls=1, **kw):
        extra = [x for k, v in kw.items() for x in (f"--{k.replace('_', '-')}", v)]
        self.run_cli("record", "--subscription", sub, "--tier", tier, "--ts", ts, "--calls", calls, *extra)

    def config(self, **cfg):
        p = self.tmp / "config.json"
        p.write_text(json.dumps(cfg))
        return p

    # ---- fixture builders -------------------------------------------------

    def claude_event(self, mid, ts, input=10, output=1, rid="r1", uid=None, model="claude-sonnet-x",
                     agent=None, session="s1", cwd="/work/proj", usage=None, text=SECRET):
        u = {"input_tokens": input, "output_tokens": output,
             "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
        if usage:
            u.update(usage)
        e = {"type": "assistant", "timestamp": ts, "sessionId": session, "cwd": cwd, "requestId": rid,
             "message": {"id": mid, "role": "assistant", "model": model,
                         "content": [{"type": "text", "text": text}], "usage": u}}
        if uid:
            e["uuid"] = uid
        if agent:
            e["agentId"] = agent
        return e

    def claude_file(self, name, events):
        path = self.tmp / "claude" / "p" / name
        self.write_jsonl(path, events)
        return path

    def codex_file(self, name, events):
        path = self.tmp / "codex" / "2026" / "11" / "04" / name
        self.write_jsonl(path, events)
        return path

    def proxy_db(self, rows, cost=True):
        p = self.tmp / "proxy.sqlite"
        c = sqlite3.connect(p)
        c.execute("create table requests (id integer primary key, started_at text, session_key text, agent text,"
                  " requested_model text, logical_model text, backend text, fresh_in int, cache_read int,"
                  " cache_write int, output int" + (", cost_usd real" if cost else "") + ")")
        for row in rows:
            cols = [k for k in row if k != "cost_usd" or cost]
            c.execute(f"insert into requests ({','.join(cols)}) values ({','.join('?' * len(cols))})",
                      [row[k] for k in cols])
        c.commit()
        c.close()
        return p

    def v2_db(self, rows, sessions=None):
        p = self.tmp / "v2.db"
        c = sqlite3.connect(p)
        c.execute("create table session_message (id text primary key, session_id text, type text, seq int,"
                  " time_created int, time_updated int, data text)")
        if sessions is not None:
            c.execute("create table session (id text primary key, directory text)")
            c.executemany("insert into session values (?,?)", sessions)
        c.executemany("insert into session_message values (?,?,?,?,?,?,?)", rows)
        c.commit()
        c.close()
        return p

    def v2_row(self, mid, provider, ts_ms, inp=10, out=4, cr=3, cw=2, cost=0.25, completed=True,
               typ="assistant", extra=None):
        data = {"model": {"id": f"m-{provider}", "providerID": provider}, "agent": "build",
                "tokens": {"input": inp, "output": out, "cache": {"read": cr, "write": cw}},
                "time": {} if not completed else {"completed": ts_ms},
                "content": SECRET, "snapshot": SECRET}
        if cost is not None:
            data["cost"] = cost
        if extra:
            data.update(extra)
        return (mid, "ses-1", typ, 0, ts_ms, ts_ms, json.dumps(data))

    # ---- quota fixtures ---------------------------------------------------

    def source_order(self, data):
        self.assertEqual([s["source"] for s in data["sources"]], SYNC_SOURCES)

    def quota(self, sql="select * from quota order by source, subscription, window, ts"):
        c = sqlite3.connect(self.db)
        c.row_factory = sqlite3.Row
        try:
            return [dict(r) for r in c.execute(sql)]
        finally:
            c.close()

    def polls_db(self, rows):
        p = self.tmp / "polls.sqlite"
        c = sqlite3.connect(p)
        c.execute("create table requests (id integer primary key, started_at text, session_key text, agent text,"
                  " requested_model text, logical_model text, backend text, fresh_in int, cache_read int,"
                  " cache_write int, output int)")
        c.execute("create table usage_polls (id integer primary key, backend text not null,"
                  " polled_at text not null, ok integer not null, windows text, problems text, error text,"
                  " schema_signature text, account text)")
        c.execute("create index usage_polls_backend_polled_at on usage_polls(backend, polled_at)")
        c.executemany("insert into usage_polls values (?,?,?,?,?,?,?,?,?)", rows)
        c.commit()
        c.close()
        return p

    def poll(self, pid, backend, ts, windows, ok=1):
        return (pid, backend, ts, ok, json.dumps(windows), SECRET, SECRET, SECRET, SECRET)

    def rate_limits(self, primary=None, secondary=None):
        limits = {}
        if primary is not None:
            limits["primary"] = primary
        if secondary is not None:
            limits["secondary"] = secondary
        return limits

    def codex_rate(self, ts, limits, info="null"):
        payload = {"type": "token_count", "rate_limits": limits}
        if info == "null":
            payload["info"] = None
        else:
            payload["info"] = {"total_token_usage": {"input_tokens": 1},
                               "last_token_usage": {"input_tokens": 1, "output_tokens": 1}}
        return {"type": "event_msg", "timestamp": ts, "payload": payload}

    def statusline(self, name, text, mtime):
        p = self.tmp / "statusline" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        os.utime(p, (mtime.timestamp(), mtime.timestamp()))
        return p

    def status_line(self, session, week, sd="2h", wd="3d"):
        return f"session {session}%, resets in {sd} · week {week}%, resets in {wd}\n"


class ClaudeIngest(Case):
    def fixture(self):
        usage = {"input_tokens": 4, "output_tokens": 496, "cache_read_input_tokens": 100,
                 "cache_creation_input_tokens": 50,
                 "iterations": [{"type": "message", "input_tokens": 2, "output_tokens": 84},
                                {"type": "advisor_message", "model": "claude-opus-x", "input_tokens": 97494,
                                 "output_tokens": 5327, "cache_read_input_tokens": 7, "cache_creation_input_tokens": 3}]}
        partial = {**usage, "output_tokens": 10, "iterations": []}
        base = {"type": "assistant", "sessionId": "s1", "cwd": "/work/proj", "requestId": "r1"}

        def line(u, ts):
            return {**base, "timestamp": ts, "message": {"id": "m1", "role": "assistant", "model": "claude-sonnet-x",
                                                         "content": [{"type": "text", "text": SECRET}], "usage": u}}
        self.root = self.tmp / "claude"
        self.write_jsonl(self.root / "p" / "s1.jsonl", [
            {"type": "user", "sessionId": "s1", "message": {"role": "user", "content": SECRET}},
            line(partial, "2026-11-04T10:00:00.000Z"),   # streaming partial, superseded by the next line
            line(usage, "2026-11-04T10:00:01.000Z"),
            {**base, "timestamp": "2026-11-04T10:00:02.000Z",
             "message": {"id": "m2", "model": "<synthetic>", "usage": {"input_tokens": 0, "output_tokens": 0}}},
        ])

    def test_stores_usage_fields_only_and_dedupes_streaming_partials(self):
        self.fixture()
        out = self.run_cli("ingest-claude", "--root", self.root)
        self.assertNotIn(SECRET, out)
        main = [r for r in self.rows() if r["kind"] == "usage"]
        self.assertEqual(len(main), 1)  # partial replaced, synthetic skipped
        r = main[0]
        self.assertEqual((r["subscription"], r["session"], r["model"], r["project"]),
                         ("claude", "s1", "claude-sonnet-x", "/work/proj"))
        self.assertEqual((r["input"], r["output"], r["cache_read"], r["cache_write"]), (4, 496, 100, 50))
        self.assertNotIn(SECRET.encode(), self.db.read_bytes())

    def test_advisor_iteration_becomes_its_own_row(self):
        self.fixture()
        self.run_cli("ingest-claude", "--root", self.root)
        adv = [r for r in self.rows() if r["kind"] == "advisor"]
        self.assertEqual(len(adv), 1)
        self.assertEqual((adv[0]["subscription"], adv[0]["model"], adv[0]["input"], adv[0]["output"]),
                         ("claude", "claude-opus-x", 97494, 5327))

    def test_ingest_is_idempotent_and_tier_flag_stamps_rows(self):
        self.fixture()
        self.run_cli("ingest-claude", "--root", self.root, "--tier", "2")
        n = len(self.rows())
        self.run_cli("ingest-claude", "--root", self.root, "--tier", "2")
        self.assertEqual(len(self.rows()), n)
        self.assertEqual({r["tier"] for r in self.rows()}, {"2"})


class CodexIngest(Case):
    def test_input_excludes_cached_and_model_comes_from_turn_context(self):
        root = self.tmp / "codex"
        usage = {"input_tokens": 1000, "cached_input_tokens": 400, "output_tokens": 50, "cache_write_input_tokens": 0}
        tc = {"type": "event_msg", "timestamp": "2026-11-04T09:00:00.000Z",
              "payload": {"type": "token_count", "info": {"total_token_usage": usage, "last_token_usage": usage}}}
        self.write_jsonl(root / "2026" / "11" / "04" / "rollout-a.jsonl", [
            {"type": "session_meta", "payload": {"id": "c1", "cwd": "/work/codex-proj"}},
            {"type": "turn_context", "payload": {"model": "gpt-x"}},
            {"type": "response_item", "payload": {"type": "message", "content": SECRET}},
            {"type": "event_msg", "timestamp": "2026-11-04T08:59:00.000Z", "payload": {"type": "token_count", "info": None}},
            tc,
            {**tc, "timestamp": "2026-11-04T09:00:01.000Z"},  # repeated event with unchanged totals
        ])
        out = self.run_cli("ingest-codex", "--root", root, "--tier", "4")
        self.assertNotIn(SECRET, out)
        (r,) = self.rows()
        self.assertEqual((r["subscription"], r["tier"], r["session"], r["model"], r["project"]),
                         ("openai", "4", "c1", "gpt-x", "/work/codex-proj"))
        self.assertEqual((r["input"], r["cache_read"], r["output"]), (600, 400, 50))
        self.assertNotIn(SECRET.encode(), self.db.read_bytes())


class OpencodeIngest(Case):
    def fixture(self, with_sessions=True):
        proxy = self.tmp / "proxy.sqlite"
        c = sqlite3.connect(proxy)
        c.execute("create table requests (id integer primary key, started_at text, session_key text, agent text,"
                  " requested_model text, logical_model text, backend text, fresh_in int, cache_read int,"
                  " cache_write int, output int)")
        c.execute("insert into requests values (1,'2026-11-04T08:00:00.000Z','ses_a','planner','m','kimi','go',10,20,30,40)")
        c.execute("insert into requests values (2,'2026-11-04T08:01:00.000Z','ses_b',null,'m2',null,'cc',1,null,null,2)")
        c.commit()
        oc = self.tmp / "opencode.db"
        if with_sessions:
            c = sqlite3.connect(oc)
            c.execute("create table session (id text primary key, directory text)")
            c.execute("insert into session values ('ses_a', '/work/repo-a')")
            c.commit()
        return proxy, oc

    def test_attributes_repository_and_agent_where_known(self):
        proxy, oc = self.fixture()
        self.run_cli("ingest-opencode", "--proxy", proxy, "--opencode-db", oc)
        a, b = self.rows()
        self.assertEqual((a["subscription"], a["tier"], a["project"], a["agent"], a["model"]),
                         ("opencode-go", "5", "/work/repo-a", "planner", "kimi"))
        self.assertIsNone(a["stage"])  # stage no longer overloads the proxy agent
        self.assertEqual((a["input"], a["cache_read"], a["cache_write"], a["output"]), (10, 20, 30, 40))
        self.assertEqual((b["subscription"], b["project"], b["agent"], b["stage"], b["model"], b["cache_read"]),
                         ("opencode-cc", None, None, None, "m2", 0))

    def test_missing_opencode_db_still_ingests_without_repository(self):
        proxy, oc = self.fixture(with_sessions=False)
        self.run_cli("ingest-opencode", "--proxy", proxy, "--opencode-db", oc)
        self.assertEqual({r["project"] for r in self.rows()}, {None})
        self.assertEqual(len(self.rows()), 2)

    def test_source_databases_are_not_modified(self):
        proxy, oc = self.fixture()
        before = (proxy.read_bytes(), oc.read_bytes())
        self.run_cli("ingest-opencode", "--proxy", proxy, "--opencode-db", oc)
        self.assertEqual((proxy.read_bytes(), oc.read_bytes()), before)


class Record(Case):
    def test_manual_entries_for_antigravity_advisor_and_jev(self):
        self.record("google", "3", "2026-11-04T12:00:00Z", calls=3, kind="antigravity")
        self.record("claude", "2", "2026-11-04T12:01:00Z", kind="advisor", model="opus", input="900", output="40")
        self.record("typesafe", "2", "2026-11-04T12:02:00Z", kind="jev")
        ag, adv, jev = self.rows()
        self.assertEqual((ag["subscription"], ag["tier"], ag["kind"], ag["calls"]), ("google", "3", "antigravity", 3))
        self.assertEqual((adv["subscription"], adv["kind"], adv["input"], adv["output"]), ("claude", "advisor", 900, 40))
        self.assertEqual((jev["subscription"], jev["kind"], jev["calls"]), ("typesafe", "jev", 1))

    def test_default_db_path_is_outside_the_repo_under_home(self):
        home = self.tmp / "home"
        env = {"HOME": str(home)}
        e = {k: v for k, v in os.environ.items() if k != "USAGE_LEDGER_DB"}
        subprocess.run([sys.executable, str(SCRIPT), "record", "--subscription", "google", "--calls", "1"],
                       env={**e, **env}, check=True, capture_output=True)
        self.assertTrue((home / ".local/state/usage-ledger/ledger.sqlite").exists())


class Report(Case):
    def test_usage_per_tier_per_day(self):
        for tier in "12345":
            self.record("sub", tier, "2026-11-04T10:00:00Z", input="10", output="1")
        self.record("sub", "1", "2026-11-04T23:00:00Z", input="5")
        self.record("sub", "1", "2026-11-05T01:00:00Z", input="7")
        out = self.run_cli("report")
        lines = [l.split("\t") for l in out.splitlines()]
        self.assertIn(["2026-11-04", "sub", "1", "2", "15", "1", "0", "0"], lines)
        self.assertIn(["2026-11-05", "sub", "1", "1", "7", "0", "0", "0"], lines)
        self.assertEqual(sum(1 for l in lines if l[0] == "2026-11-04"), 5)

    def test_days_are_london_days(self):
        self.record("sub", "1", "2026-07-01T23:30:00Z", input="5")  # 00:30 on 2 July in London
        self.assertIn("2026-07-02\tsub\t1\t1\t5", self.run_cli("report"))
        self.assertIn("2026-07-02\tsub", self.run_cli("report", "--day", "2026-07-02"))
        self.assertNotIn("sub", self.run_cli("report", "--day", "2026-07-01"))

    def test_tier_from_config_mapping_and_unattributed(self):
        self.run_cli("record", "--subscription", "openai", "--ts", "2026-11-04T10:00:00Z",
                     "--project", "/work/spec/sub", "--model", "gpt-x")
        self.run_cli("record", "--subscription", "openai", "--ts", "2026-11-04T10:00:00Z", "--project", "/other")
        cfg = self.config(tier_map=[{"project": "/work/spec", "model": "gpt-x", "tier": "4"}])
        out = self.run_cli("report", "--config", cfg)
        self.assertIn("2026-11-04\topenai\t4\t1", out)
        self.assertIn("2026-11-04\topenai\tunattributed\t1", out)

    def test_filters_by_project_and_stage(self):
        self.record("s", "5", "2026-11-04T10:00:00Z", project="/repo-a", stage="plan", input="1")
        self.record("s", "5", "2026-11-04T10:00:00Z", project="/repo-b", stage="build", input="2")
        out = self.run_cli("report", "--project", "/repo-a", "--stage", "plan")
        self.assertIn("\t5\t1\t1\t", out)
        self.assertNotIn("\t5\t1\t2\t", out)

    def test_claude_plan_limit_windows_per_session(self):
        self.record("claude", "2", "2026-11-04T00:00:00Z", session="a", input="10")
        self.record("claude", "2", "2026-11-04T04:59:00Z", session="b", input="20", output="1")
        self.record("claude", "2", "2026-11-04T05:00:00Z", session="a", input="40")  # exactly 5h: new window
        self.record("openai", "4", "2026-11-04T00:00:00Z", session="x", input="99")  # not Claude: no window
        out = self.run_cli("report")
        win = [l.split("\t") for l in out.splitlines() if l.startswith("window\t")]
        self.assertEqual(sorted(win), sorted([
            ["window", "a", "2026-11-04T00:00:00+00:00", "2026-11-04T05:00:00+00:00", "10"],
            ["window", "b", "2026-11-04T00:00:00+00:00", "2026-11-04T05:00:00+00:00", "21"],
            ["window", "a", "2026-11-04T05:00:00+00:00", "2026-11-04T10:00:00+00:00", "40"]]))


class Check(Case):
    CFG = {"thresholds": {"claude": {"unit": "tokens", "window_hours": 5, "limit": 1000,
                                     "downgrade_at": 0.7, "skip_tier3_at": 0.9}}}
    NOW = "2026-11-04T12:00:00Z"

    def check(self, tokens, expect, state, cfg=None, extra=()):
        self.db.unlink(missing_ok=True)
        if tokens is not None:
            self.record("claude", "2", "2026-11-04T10:00:00Z", input=str(tokens))
        out = self.run_cli("check", "--config", self.config(**(cfg or self.CFG)), "--now", self.NOW, *extra, expect=expect)
        self.assertEqual(out.split("\t")[:2], ["claude", state])

    def test_states_cross_thresholds_before_the_limit(self):
        self.check(None, 0, "ok")
        self.check(699, 0, "ok")
        self.check(700, 1, "downgrade-model")
        self.check(899, 1, "downgrade-model")
        self.check(900, 2, "skip-tier3")      # still below the limit of 1000

    def test_rows_outside_the_window_do_not_count(self):
        self.record("claude", "2", "2026-11-04T06:59:00Z", input="5000")  # 5h01m before now
        self.record("claude", "2", "2026-11-04T10:00:00Z", input="10")
        out = self.run_cli("check", "--config", self.config(**self.CFG), "--now", self.NOW)
        self.assertTrue(out.startswith("claude\tok\t10/1000"), out)

    def test_calls_unit_and_exit_code_is_the_worst_state(self):
        cfg = {"thresholds": {**self.CFG["thresholds"],
                              "google": {"unit": "calls", "window_hours": 24, "limit": 10,
                                         "downgrade_at": 0.5, "skip_tier3_at": 0.8}}}
        self.record("google", "3", "2026-11-04T01:00:00Z", calls=8, kind="antigravity")
        self.record("claude", "2", "2026-11-04T10:00:00Z", input="800")
        out = self.run_cli("check", "--config", self.config(**cfg), "--now", self.NOW, expect=2)
        self.assertIn("claude\tdowngrade-model", out)
        self.assertIn("google\tskip-tier3", out)

    def test_invalid_config_is_rejected_with_exit_3(self):
        bad = {"thresholds": {"claude": {**self.CFG["thresholds"]["claude"], "downgrade_at": 0.95}}}
        self.run_cli("check", "--config", self.config(**bad), expect=3)
        self.run_cli("check", "--config", self.config(thresholds={"x": {"unit": "usd"}}), expect=3)

    def test_example_config_is_valid(self):
        example = SCRIPT.with_name("usage-ledger.example.json")
        self.run_cli("check", "--config", example, "--now", self.NOW)

    def test_status_alias_matches_check(self):
        cfg = self.config(**self.CFG, quota_thresholds={"claude": {"5h": QuotaCheck.T}})
        for tokens, pct, expect in ((100, 20, 0), (700, 20, 1), (900, 95, 2)):
            self.db.unlink(missing_ok=True)
            self.record("claude", "2", "2026-11-04T10:00:00Z", input=str(tokens))
            c = sqlite3.connect(self.db)
            try:
                c.execute("insert into quota values ('s','claude','5h','2026-11-04T11:00:00Z',?,null,null)", (pct,))
                c.commit()
            finally:
                c.close()
            want = self.run_proc("check", "--config", cfg, "--now", self.NOW)
            got = self.run_proc("status", "--config", cfg, "--now", self.NOW)
            self.assertEqual(want.returncode, expect, want.stdout + want.stderr)
            self.assertEqual(got.returncode, want.returncode, got.stdout + got.stderr)
            self.assertEqual(got.stdout, want.stdout)
        bad_cfg = self.config(thresholds={"x": {"unit": "usd"}})
        want_bad = self.run_proc("check", "--config", bad_cfg, "--now", self.NOW)
        got_bad = self.run_proc("status", "--config", bad_cfg, "--now", self.NOW)
        self.assertEqual((want_bad.returncode, got_bad.returncode), (3, 3))
        unknown = self.run_proc("statuz", "--config", cfg, "--now", self.NOW)
        self.assertEqual(unknown.returncode, 2, unknown.stdout + unknown.stderr)


class QuotaCheck(Case):
    NOW = "2026-12-04T12:00:00Z"
    T = {"downgrade_at": 70, "skip_tier3_at": 90, "max_age_hours": 6}

    def put(self, pct, ts="2026-12-04T11:00:00Z", sub="claude", window="5h"):
        self.run_cli("report")  # creates the schema
        c = sqlite3.connect(self.db)
        try:
            c.execute("insert into quota values ('s',?,?,?,?,null,null)", (sub, window, ts, pct))
            c.commit()
        finally:
            c.close()

    def qcheck(self, t=None, expect=0, **cfg):
        qt = cfg.pop("quota_thresholds", {"claude": {"5h": t or self.T}})
        return self.run_cli("check", "--config", self.config(quota_thresholds=qt, **cfg),
                            "--now", self.NOW, expect=expect)

    def test_states_at_the_boundaries(self):
        for pct, expect, state in ((69.99, 0, "ok"), (70, 1, "downgrade-model"), (89.99, 1, "downgrade-model"),
                                   (90, 2, "skip-tier3"), (100, 2, "skip-tier3")):
            self.db.unlink(missing_ok=True)
            self.put(pct)
            out = self.qcheck(expect=expect)
            self.assertEqual(out.split("\t")[:3], ["claude", "5h", state], out)
            self.assertIn(f"{pct:g}% (sample 2026-12-04T11:00:00Z)", out)
        self.db.unlink()
        self.put(89.99999)  # just under the skip threshold: never printed as 90%
        out = self.qcheck(expect=1)
        self.assertIn("downgrade-model\t89.99999% (sample", out)

    def test_a_window_that_reset_after_the_sample_is_empty_as_in_route(self):
        self.put(100)
        self.assertEqual(self.qcheck(expect=2).split("\t")[2], "skip-tier3")
        c = sqlite3.connect(self.db)
        try:
            c.execute("update quota set resets_at='2026-12-04T11:30:00Z'")
            c.commit()
        finally:
            c.close()
        self.assertEqual(self.qcheck().split("\t")[2], "ok")

    def test_newest_sample_wins_over_an_older_higher_one(self):
        self.put(95, ts="2026-12-04T10:00:00Z")  # same second: string order and time order differ
        self.put(10, ts="2026-12-04T10:00:00.500Z")
        self.assertEqual(self.qcheck().split("\t")[2], "ok")
        self.db.unlink()
        self.put(10, ts="2026-12-04T10:00:00Z")
        self.put(95, ts="2026-12-04T10:00:00.500Z")
        self.assertEqual(self.qcheck(expect=2).split("\t")[2], "skip-tier3")

    def test_unparseable_sample_ts_is_skipped(self):
        self.put(99, ts="not-a-date")
        self.assertEqual(self.qcheck().split("\t")[2], "unknown")  # positive control: the row exists
        self.put(95, ts="2026-12-04T11:00:00Z")
        self.assertEqual(self.qcheck(expect=2).split("\t")[2], "skip-tier3")

    def test_stale_or_missing_sample_is_unknown_and_never_blocks(self):
        out = self.qcheck()  # no ledger rows at all
        self.assertEqual(out.strip(), "claude\t5h\tunknown\tno recent sample")
        self.put(99, ts="2026-12-04T05:59:00Z")  # 6h01m old
        self.assertEqual(self.qcheck().strip(), "claude\t5h\tunknown\tno recent sample")
        self.assertEqual(self.qcheck({**self.T, "max_age_hours": 7}, expect=2).split("\t")[2], "skip-tier3")

    def test_sample_after_now_is_ignored(self):
        self.put(99, ts="2026-12-04T12:00:01Z")
        self.put(5, ts="2026-12-04T11:00:00Z")
        self.assertEqual(self.qcheck().split("\t")[2], "ok")
        self.db.unlink()
        self.put(99, ts="2026-12-04T12:00:01Z")
        self.assertEqual(self.qcheck().split("\t")[2], "unknown")

    def test_invalid_config_values_exit_3(self):
        bad = [{"downgrade_at": 0, "skip_tier3_at": 90, "max_age_hours": 6},
               {"downgrade_at": 91, "skip_tier3_at": 90, "max_age_hours": 6},
               {"downgrade_at": 70, "skip_tier3_at": 101, "max_age_hours": 6},
               {"downgrade_at": 70, "skip_tier3_at": 90, "max_age_hours": 0},
               {"downgrade_at": True, "skip_tier3_at": 90, "max_age_hours": 6},
               {"downgrade_at": 70, "skip_tier3_at": 90, "max_age_hours": True},
               {"downgrade_at": 70, "skip_tier3_at": float("inf"), "max_age_hours": 6},
               {"downgrade_at": 70, "skip_tier3_at": 90, "max_age_hours": float("nan")},
               {"downgrade_at": "70", "skip_tier3_at": 90, "max_age_hours": 6},
               {"downgrade_at": 70, "skip_tier3_at": 90},
               {"downgrade_at": 70, "skip_tier3_at": 90, "max_age_hours": 1e20}]
        for t in bad:
            self.qcheck(t, expect=3)
        self.qcheck(quota_thresholds={"claude": {"1d": self.T}}, expect=3)
        self.qcheck(quota_thresholds=[], expect=3)
        self.qcheck(quota_thresholds={"claude": []}, expect=3)
        huge = self.tmp / "huge.json"
        huge.write_text('{"quota_thresholds": {"claude": {"5h": {"downgrade_at": %s, "skip_tier3_at": 90, '
                        '"max_age_hours": 6}}}}' % ("9" * 401))
        self.run_cli("check", "--config", huge, "--now", self.NOW, expect=3)

    def test_underscore_keys_are_ignored(self):
        self.qcheck(_note="x")

    def test_exit_code_combines_token_and_quota_states(self):
        tok = {"thresholds": Check.CFG["thresholds"]}
        self.record("claude", "2", "2026-12-04T10:00:00Z", input="800")  # token state 1
        self.put(95)  # quota state 2
        out = self.qcheck(expect=2, **tok)
        self.assertIn("claude\tdowngrade-model\t800/1000", out)
        self.assertIn("claude\t5h\tskip-tier3", out)
        self.db.unlink()
        self.record("claude", "2", "2026-12-04T10:00:00Z", input="950")  # token state 2
        self.put(10)
        self.qcheck(expect=2, **tok)

    def test_real_thresholds_file_loads_and_names_match_the_ledger(self):
        path = SCRIPT.with_name("usage-ledger.thresholds.json")
        cfg = json.loads(path.read_text())
        subs = {"claude", "openai", "opencode-go", "opencode-cc", "antigravity", "antigravity-3p"}
        self.assertEqual(set(cfg["quota_thresholds"]), subs)
        for sub, windows in cfg["quota_thresholds"].items():
            self.assertTrue(set(windows) <= {"5h", "7d", "month"} and {"5h", "7d"} <= set(windows), sub)
        out = self.run_cli("check", "--config", path, "--now", self.NOW)
        self.assertEqual(out.count("unknown"), sum(len(w) for w in cfg["quota_thresholds"].values()))


class Migration(Case):
    def legacy(self, version=1):
        c = sqlite3.connect(self.db)
        c.execute(LEGACY_SCHEMA)
        c.execute("insert into usage (source,key,ts,subscription,tier,kind,session,model,project,stage,calls,"
                  "input,output,cache_read,cache_write) values ('opencode','1','2026-11-04T08:00:00.000Z',"
                  "'opencode-go','5','usage','s1','kimi','/repo','planner',1,10,20,30,40)")
        c.execute("insert into usage (source,key,ts,subscription,tier,kind,session,model,project,stage,calls,"
                  "input,output,cache_read,cache_write) values ('manual','x','2026-11-04T09:00:00.000Z',"
                  "'claude','2','usage',null,null,null,'build',1,5,0,0,0)")
        c.execute(f"pragma user_version={version}")
        c.commit()
        c.close()

    def test_v1_proxy_stage_moves_to_agent_and_manual_stage_stays(self):
        self.legacy(1)
        before = self.rows()
        self.run_cli("report")
        after = self.rows()
        self.assertEqual([(r["source"], r["key"], r["calls"], r["input"]) for r in after],
                         [(r["source"], r["key"], r["calls"], r["input"]) for r in before])
        oc = next(r for r in after if r["source"] == "opencode")
        man = next(r for r in after if r["source"] == "manual")
        self.assertEqual((oc["agent"], oc["stage"]), ("planner", None))
        self.assertEqual((man["agent"], man["stage"]), (None, "build"))
        c = sqlite3.connect(self.db)
        try:
            self.assertEqual(c.execute("pragma user_version").fetchone()[0], 2)
            cols = [r[1] for r in c.execute("pragma table_info(usage)")]
            self.assertEqual(cols[-2:], ["agent", "cost_usd"])
        finally:
            c.close()
        self.run_cli("report")
        self.assertEqual(self.rows(), after)

    def test_future_version_is_refused_without_mutation(self):
        c = sqlite3.connect(self.db)
        c.execute(LEGACY_SCHEMA)
        c.execute("insert into usage (source,key,ts,subscription) values ('manual','x','2026-11-04T09:00:00.000Z','claude')")
        c.execute("pragma user_version=3")
        c.commit()
        before = [r[1] for r in c.execute("pragma table_info(usage)")]
        c.close()
        self.run_cli("report", expect=3)
        c = sqlite3.connect(self.db)
        try:
            self.assertEqual(c.execute("pragma user_version").fetchone()[0], 3)
            self.assertEqual([r[1] for r in c.execute("pragma table_info(usage)")], before)
            self.assertEqual(c.execute("select count(*) from usage").fetchone()[0], 1)
        finally:
            c.close()

    def test_failed_migration_rolls_back_version(self):
        c = sqlite3.connect(self.db)
        c.execute(LEGACY_SCHEMA)
        c.execute("insert into usage (source,key,ts,subscription,stage) "
                  "values ('opencode','k','2026-11-04T09:00:00.000Z','opencode-go','planner')")
        c.execute("create trigger fail_stage before update on usage "
                  "begin select raise(ABORT, 'forced migration failure'); end")
        c.execute("pragma user_version=1")
        c.commit()
        before = [r[1] for r in c.execute("pragma table_info(usage)")]
        c.close()
        self.run_cli("report", expect=3)
        c = sqlite3.connect(self.db)
        try:
            self.assertEqual(c.execute("pragma user_version").fetchone()[0], 1)
            self.assertEqual([r[1] for r in c.execute("pragma table_info(usage)")], before)
            self.assertEqual(c.execute("select stage from usage").fetchone()[0], "planner")
            self.assertEqual(c.execute("select count(*) from sqlite_master where name='cursor'").fetchone()[0], 0)
            c.execute("drop trigger fail_stage")
            c.commit()
        finally:
            c.close()
        self.run_cli("report")
        (row,) = self.rows()
        self.assertEqual((row["agent"], row["stage"]), ("planner", None))


class SyncSurface(Case):
    def test_cursor_schema_marks_are_allow_listed(self):
        t = utcnow() - timedelta(hours=1)
        self.claude_file("a.jsonl", [self.claude_event("m1", iso(t))])
        self.sync("--claude-root", self.tmp / "claude")
        self.assertGreater(len(self.rows()), 0)
        c = sqlite3.connect(self.db)
        try:
            self.assertEqual([r[1] for r in c.execute("pragma table_info(cursor)")], ["source", "path", "mark"])
        finally:
            c.close()
        for (source, path), mark in self.marks().items():
            self.assertEqual(mark["schema_version"], 2)
            self.assertNotIn(SECRET, path + json.dumps(mark))
        status = self.mark("claude")
        self.assertEqual(status["status"], "ok")
        self.assertGreaterEqual(status["rows_seen"], 1)
        self.assertIn("rejected", status)

    def test_json_key_set_is_allow_listed_and_path_free(self):
        t = utcnow() - timedelta(hours=1)
        self.claude_file("a.jsonl", [self.claude_event("m1", iso(t))])
        p = self.run_proc("sync", "--claude-root", self.tmp / "claude", "--codex-root", self.tmp / "none-codex",
                          "--proxy", self.tmp / "none-proxy.sqlite", "--opencode-db", self.tmp / "none-v2.db",
                          "--statusline-root", self.tmp / "statusline", "--json")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        data = json.loads(p.stdout)
        self.assertEqual(data["schema_version"], 2)
        self.source_order(data)
        for mutated in (data["sources"] + [{"source": "extra"}], data["sources"][:-1]):
            with self.assertRaises(AssertionError):
                self.source_order({"sources": mutated})
        for s in data["sources"]:
            self.assertEqual(list(s), JSON_COLS)
        self.assertNotIn(str(self.tmp), p.stdout)
        self.assertNotIn("/", p.stdout)
        self.assertNotIn(SECRET, p.stdout + p.stderr)


class Fingerprint(Case):
    def test_size_and_mtime_changes_reread(self):
        t = utcnow() - timedelta(hours=1)
        path = self.claude_file("a.jsonl", [self.claude_event("m1", iso(t))])
        st = path.stat()
        out = self.table(self.sync("--claude-root", self.tmp / "claude"))
        self.assertEqual(out["claude"]["inserted"], "1")
        out = self.table(self.sync("--claude-root", self.tmp / "claude"))
        self.assertEqual(out["claude"]["inserted"], "0")  # unchanged: cursor skip

        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))  # mtime-only
        out = self.table(self.sync("--claude-root", self.tmp / "claude"))
        self.assertEqual(out["claude"]["inserted"], "0")
        self.assertEqual(out["claude"]["unchanged"], "1")

        st2 = path.stat()
        with path.open("a") as f:
            f.write(json.dumps(self.claude_event("m2", iso(t + timedelta(seconds=1)))) + "\n")
        os.utime(path, ns=(st2.st_atime_ns, st2.st_mtime_ns))  # size-only
        out = self.table(self.sync("--claude-root", self.tmp / "claude"))
        self.assertEqual(out["claude"]["inserted"], "1")
        self.assertEqual(len(self.rows()), 2)


class V2Sync(Case):
    def test_allow_listed_numbers_pending_and_rejections(self):
        ms = epoch_ms(utcnow() - timedelta(minutes=5))
        self.v2_db([
            self.v2_row("v1", "openai", ms),
            self.v2_row("v2", "google", ms - 1000, inp=5, out=6, cr=7, cw=8, cost=0),
            self.v2_row("v3", "deepseek", ms - 2000, inp=1, out=2, cr=0, cw=0, cost=None),
            self.v2_row("v4", "opencode-go", ms - 3000),
            self.v2_row("v5", "openai", ms - 4000, typ="user"),
            self.v2_row("v6", "openai", ms - 5000, completed=False),
            ("v7", "ses-1", "assistant", 0, ms - 6000, ms - 6000, "not-json-" + SECRET),
            self.v2_row("v8", "unknown-provider", ms - 7000),
            self.v2_row("v9", "openai", ms - 8000, inp=-1),
        ])
        out = self.table(self.sync("--opencode-db", self.tmp / "v2.db"))
        self.assertEqual(out["opencode-v2"]["status"], "ok")
        got = {r["key"]: r for r in self.rows()}
        self.assertEqual(set(got), {"v1", "v2", "v3"})
        a = got["v1"]
        self.assertEqual((a["subscription"], a["input"], a["output"], a["cache_read"], a["cache_write"],
                          a["cost_usd"]), ("openai", 10, 4, 3, 2, 0.25))
        self.assertEqual((a["session"], a["agent"], a["tier"], a["project"]), ("ses-1", "build", None, None))
        self.assertEqual(got["v2"]["subscription"], "google")
        self.assertEqual(got["v2"]["cost_usd"], 0)
        self.assertEqual(got["v3"]["subscription"], "deepseek")
        self.assertIsNone(got["v3"]["cost_usd"])
        status = self.mark("opencode-v2")
        self.assertEqual(status["rejected"], 3)  # malformed json + unknown provider + negative tokens
        stored = self.mark("opencode-v2", str(self.tmp / "v2.db"))
        self.assertEqual(stored["pending_ids"], ["v6"])
        self.assertNotIn(SECRET, json.dumps(status) + json.dumps(stored))
        for f in glob.glob(str(self.db) + "*"):
            self.assertNotIn(SECRET.encode(), Path(f).read_bytes())

    def test_pending_finalized_beyond_overlap_and_missing_pending(self):
        now = utcnow()
        old = epoch_ms(now - timedelta(hours=8))
        self.v2_db([self.v2_row("p1", "openai", old, completed=False),
                    self.v2_row("f1", "openai", epoch_ms(now - timedelta(hours=1)))],
                   sessions=[("ses-1", "/work/repo")])
        self.sync("--opencode-db", self.tmp / "v2.db")
        self.assertEqual([r["key"] for r in self.rows()], ["f1"])
        self.assertEqual(self.mark("opencode-v2", str(self.tmp / "v2.db"))["pending_ids"], ["p1"])
        c = sqlite3.connect(self.tmp / "v2.db")
        data = json.loads(c.execute("select data from session_message where id='p1'").fetchone()[0])
        data["time"] = {"completed": old}
        c.execute("update session_message set data=? where id='p1'", (json.dumps(data),))
        c.commit()
        c.close()
        out = self.table(self.sync("--opencode-db", self.tmp / "v2.db"))
        self.assertEqual(out["opencode-v2"]["inserted"], "1")
        got = {r["key"]: r for r in self.rows()}
        self.assertEqual(set(got), {"f1", "p1"})
        self.assertEqual(got["p1"]["project"], "/work/repo")
        self.assertEqual(self.mark("opencode-v2", str(self.tmp / "v2.db"))["pending_ids"], [])

    def test_missing_pending_is_unavailable_not_fabricated(self):
        self.v2_db([self.v2_row("p1", "openai", epoch_ms(utcnow() - timedelta(minutes=5)), completed=False)])
        self.sync("--opencode-db", self.tmp / "v2.db")
        self.assertEqual(self.mark("opencode-v2", str(self.tmp / "v2.db"))["pending_ids"], ["p1"])
        c = sqlite3.connect(self.tmp / "v2.db")
        c.execute("delete from session_message where id='p1'")
        c.commit()
        c.close()
        self.sync("--opencode-db", self.tmp / "v2.db")
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.mark("opencode-v2", str(self.tmp / "v2.db"))["pending_ids"], [])


class Incremental(Case):
    def test_double_sync_append_and_explicit_older_since(self):
        t = utcnow() - timedelta(hours=1)
        path = self.claude_file("a.jsonl", [self.claude_event("m1", iso(t))])
        out = self.table(self.sync("--claude-root", self.tmp / "claude"))
        self.assertEqual(out["claude"]["inserted"], "1")
        first = self.rows()
        out = self.table(self.sync("--claude-root", self.tmp / "claude"))
        self.assertEqual(out["claude"]["inserted"], "0")
        self.assertEqual(out["claude"]["updated"], "0")
        self.assertEqual(self.rows(), first)
        with path.open("a") as f:
            f.write(json.dumps(self.claude_event("m2", iso(t + timedelta(seconds=1)))) + "\n")
        out = self.table(self.sync("--claude-root", self.tmp / "claude"))
        self.assertEqual(out["claude"]["inserted"], "1")
        self.assertEqual(len(self.rows()), 2)

    def test_explicit_older_since_imports_old_fixture(self):
        old = utcnow() - timedelta(days=40)
        self.claude_file("a.jsonl", [self.claude_event("m1", iso(old))])
        out = self.table(self.sync("--claude-root", self.tmp / "claude"))
        self.assertEqual(out["claude"]["inserted"], "0")
        self.assertEqual(self.rows(), [])
        out = self.table(self.sync("--claude-root", self.tmp / "claude", "--since", old.date().isoformat()))
        self.assertEqual(out["claude"]["inserted"], "1")

    def test_malformed_line_then_appended_final_is_visible(self):
        path = self.tmp / "claude" / "p" / "a.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{"partial": ' + SECRET + "\n")
        out = self.table(self.sync("--claude-root", self.tmp / "claude"))
        self.assertEqual(out["claude"]["inserted"], "0")
        self.assertGreaterEqual(self.mark("claude")["rejected"], 1)
        t = utcnow() - timedelta(hours=1)
        with path.open("a") as f:
            f.write(json.dumps(self.claude_event("m1", iso(t))) + "\n")
        out = self.table(self.sync("--claude-root", self.tmp / "claude"))
        self.assertEqual(out["claude"]["inserted"], "1")


class ClaudeSync(Case):
    def test_streaming_partial_final_advisor_and_agent(self):
        t = utcnow() - timedelta(hours=1)
        usage = {"input_tokens": 4, "output_tokens": 496, "cache_read_input_tokens": 100,
                 "cache_creation_input_tokens": 50,
                 "iterations": [{"type": "message", "input_tokens": 2, "output_tokens": 84},
                                {"type": "advisor_message", "model": "claude-opus-x", "input_tokens": 97494,
                                 "output_tokens": 5327, "cache_read_input_tokens": 7,
                                 "cache_creation_input_tokens": 3}]}
        a = self.claude_event("m1", iso(t), usage={**usage, "output_tokens": 10, "iterations": []}, agent="build")
        b = self.claude_event("m1", iso(t + timedelta(seconds=1)), usage=usage, agent="build")
        self.claude_file("a.jsonl", [a, b])
        self.sync("--claude-root", self.tmp / "claude")
        rows = self.rows()
        main = [r for r in rows if r["kind"] == "usage"]
        adv = [r for r in rows if r["kind"] == "advisor"]
        self.assertEqual((len(main), len(adv)), (1, 1))
        self.assertEqual((main[0]["output"], main[0]["agent"]), (496, "build"))
        self.assertEqual((adv[0]["key"], adv[0]["model"], adv[0]["input"]),
                         ("m1:r1:adv1", "claude-opus-x", 97494))

    def test_old_duplicate_in_later_file_never_replaces_final(self):
        t = utcnow() - timedelta(hours=1)
        self.claude_file("a-main.jsonl", [self.claude_event("m1", iso(t + timedelta(seconds=5)), input=100)])
        dup = self.claude_file("z-sub.jsonl", [self.claude_event("m1", iso(t + timedelta(seconds=1)), input=1)])
        self.sync("--claude-root", self.tmp / "claude")
        (r,) = self.rows()
        self.assertEqual(r["input"], 100)
        st = dup.stat()
        os.utime(dup, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))
        out = self.table(self.sync("--claude-root", self.tmp / "claude"))
        self.assertEqual((out["claude"]["inserted"], out["claude"]["updated"]), ("0", "0"))
        (r,) = self.rows()
        self.assertEqual(r["input"], 100)


class Privacy(Case):
    def test_secret_never_reaches_ledger_or_output(self):
        t = utcnow() - timedelta(hours=1)
        self.claude_file("a.jsonl", [self.claude_event("m1", iso(t))])
        self.codex_file("a.jsonl", [
            {"type": "session_meta", "payload": {"id": "c1", "cwd": "/work/codex"}},
            {"type": "turn_context", "payload": {"model": "gpt-x"}},
            {"type": "response_item", "payload": {"type": "message", "content": SECRET}},
            {"type": "event_msg", "timestamp": iso(t), "payload": {"type": "token_count", "info": {
                "total_token_usage": {"input_tokens": 10, "cached_input_tokens": 0, "output_tokens": 1},
                "last_token_usage": {"input_tokens": 10, "cached_input_tokens": 0, "output_tokens": 1}}}},
        ])
        proxy = self.proxy_db([{"id": 1, "started_at": iso(t), "session_key": "s1", "agent": "planner",
                                "logical_model": "kimi", "requested_model": None, "backend": "go",
                                "fresh_in": 10, "cache_read": 20, "cache_write": 30, "output": 40,
                                "cost_usd": 0.5}])
        self.v2_db([self.v2_row("v1", "openai", epoch_ms(t))])
        procs = [
            self.run_proc("ingest-claude", "--root", self.tmp / "claude"),
            self.run_proc("ingest-codex", "--root", self.tmp / "codex"),
            self.run_proc("ingest-opencode", "--proxy", proxy, "--opencode-db", self.tmp / "missing.db"),
            self.run_proc("sync", "--claude-root", self.tmp / "claude", "--codex-root", self.tmp / "codex",
                          "--proxy", proxy, "--opencode-db", self.tmp / "v2.db",
                          "--statusline-root", self.tmp / "statusline"),
            self.run_proc("sync", "--claude-root", self.tmp / "claude", "--codex-root", self.tmp / "codex",
                          "--proxy", proxy, "--opencode-db", self.tmp / "v2.db",
                          "--statusline-root", self.tmp / "statusline", "--json"),
            self.run_proc("report"),
        ]
        self.assertTrue(all(p.returncode == 0 for p in procs), [(p.returncode, p.stderr) for p in procs])
        self.assertGreaterEqual(len(self.rows()), 4)
        for p in procs:
            self.assertNotIn(SECRET, p.stdout)
            self.assertNotIn(SECRET, p.stderr)
        for f in glob.glob(str(self.db) + "*"):
            self.assertNotIn(SECRET.encode(), Path(f).read_bytes())

    def test_malformed_secret_line_is_not_echoed(self):
        path = self.tmp / "claude" / "p" / "a.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{not json " + SECRET + "\n")
        p = self.run_proc("sync", "--claude-root", self.tmp / "claude", "--codex-root", self.tmp / "none-codex",
                          "--proxy", self.tmp / "none-proxy.sqlite", "--opencode-db", self.tmp / "none-v2.db",
                          "--statusline-root", self.tmp / "statusline")
        self.assertEqual(p.returncode, 0)
        self.assertNotIn(SECRET, p.stdout + p.stderr)


class Immutability(Case):
    def test_sql_sources_are_read_only(self):
        t = utcnow() - timedelta(hours=1)
        proxy = self.proxy_db([{"id": 1, "started_at": iso(t), "session_key": "s1", "agent": "planner",
                                "logical_model": "kimi", "requested_model": None, "backend": "go",
                                "fresh_in": 10, "cache_read": 20, "cache_write": 30, "output": 40,
                                "cost_usd": 0.5}])
        v2 = self.v2_db([self.v2_row("v1", "openai", epoch_ms(t))])
        before = (proxy.read_bytes(), v2.read_bytes())
        out = self.table(self.sync("--proxy", proxy, "--opencode-db", v2))
        self.assertGreater(int(out["opencode"]["inserted"]) + int(out["opencode-v2"]["inserted"]), 0)
        self.assertEqual((proxy.read_bytes(), v2.read_bytes()), before)


class Sources(Case):
    def test_proxy_without_cost_column_stores_null(self):
        t = utcnow() - timedelta(hours=1)
        proxy = self.proxy_db([{"id": 1, "started_at": iso(t), "session_key": "s1", "agent": "planner",
                                "logical_model": "kimi", "requested_model": None, "backend": "go",
                                "fresh_in": 10, "cache_read": 20, "cache_write": 30, "output": 40,
                                "cost_usd": 0.5}], cost=False)
        out = self.table(self.sync("--proxy", proxy))
        self.assertEqual(out["opencode"]["inserted"], "1")
        (r,) = self.rows()
        self.assertIsNone(r["cost_usd"])  # unavailable, distinct from an observed numeric zero

    def test_missing_is_visible_and_healthy_source_still_ingests(self):
        t = utcnow() - timedelta(hours=1)
        self.codex_file("a.jsonl", [
            {"type": "session_meta", "payload": {"id": "c1", "cwd": "/work/codex"}},
            {"type": "turn_context", "payload": {"model": "gpt-x"}},
            {"type": "event_msg", "timestamp": iso(t), "payload": {"type": "token_count", "info": {
                "total_token_usage": {"input_tokens": 10, "cached_input_tokens": 0, "output_tokens": 1},
                "last_token_usage": {"input_tokens": 10, "cached_input_tokens": 0, "output_tokens": 1}}}},
        ])
        out = self.table(self.sync("--codex-root", self.tmp / "codex"))
        self.assertEqual(out["claude"]["status"], "missing")
        self.assertEqual(out["codex"]["status"], "ok")
        self.assertEqual(out["codex"]["inserted"], "1")
        self.assertEqual(out["opencode"]["status"], "missing")
        self.assertEqual(out["opencode-v2"]["status"], "missing")

    def test_incompatible_sources_exit3_redacted_and_others_attempted(self):
        t = utcnow() - timedelta(hours=1)
        self.claude_file("a.jsonl", [self.claude_event("m1", iso(t))])
        bad = self.tmp / "bad.sqlite"
        bad.write_text("not a database " + SECRET)
        p = self.run_proc("sync", "--claude-root", self.tmp / "claude", "--codex-root", self.tmp / "none-codex",
                          "--proxy", bad, "--opencode-db", bad, "--statusline-root", self.tmp / "statusline")
        self.assertEqual(p.returncode, 3, p.stdout + p.stderr)
        out = self.table(p.stdout)
        self.assertEqual(out["opencode"]["status"], "error")
        self.assertEqual(out["opencode-v2"]["status"], "error")
        self.assertEqual(out["claude"]["inserted"], "1")
        self.assertNotIn(str(bad), p.stdout + p.stderr)
        self.assertNotIn(SECRET, p.stdout + p.stderr)


class LegacyStageCompat(Case):
    def test_proxy_stage_report_alias_after_migration(self):
        c = sqlite3.connect(self.db)
        c.execute(LEGACY_SCHEMA)
        c.execute("insert into usage (source,key,ts,subscription,tier,kind,session,model,project,stage,calls,"
                  "input,output,cache_read,cache_write) values ('opencode','1','2026-11-04T08:00:00.000Z',"
                  "'opencode-go','5','usage','s1','kimi','/repo','planner',1,10,20,30,40)")
        c.execute("insert into usage (source,key,ts,subscription,tier,kind,session,model,project,stage,calls,"
                  "input,output,cache_read,cache_write) values ('manual','x','2026-11-04T09:00:00.000Z',"
                  "'claude','2','usage',null,null,null,'build',1,5,0,0,0)")
        c.execute("pragma user_version=1")
        c.commit()
        c.close()
        migrated = self.run_cli("report", "--stage", "planner")
        self.assertIn("2026-11-04\topencode-go\t5\t1\t10\t20\t30\t40", migrated)

        other = self.tmp / "b.sqlite"
        c = sqlite3.connect(other)
        c.execute("create table usage (source text,key text,ts text,subscription text,tier text,kind text,"
                  "session text,model text,project text,stage text,calls int,input int,output int,"
                  "cache_read int,cache_write int,agent text,cost_usd real,primary key(source,key))")
        c.execute("insert into usage values ('opencode','1','2026-11-04T08:00:00.000Z','opencode-go','5',"
                  "'usage','s1','kimi','/repo',null,1,10,20,30,40,'planner',null)")
        c.commit()
        c.close()
        direct = self.run_cli("report", "--stage", "planner", env={"USAGE_LEDGER_DB": str(other)})
        self.assertEqual(migrated, direct)
        self.assertIn("2026-11-04\tclaude\t2\t1\t5\t0\t0\t0", self.run_cli("report", "--stage", "build"))


class U1Fixes(Case):
    def test_saved_floors_survive_routine_sync(self):
        old = utcnow() - timedelta(days=30)
        day = (old - timedelta(days=1)).date().isoformat()
        path = self.claude_file("a.jsonl", [self.claude_event("m1", iso(old))])
        codex = self.codex_file("c.jsonl", [])
        proxy = self.proxy_db([dict(id=1, started_at=iso(old), backend="go", fresh_in=1)])
        v2 = self.v2_db([self.v2_row("v1", "openai", epoch_ms(old))])
        args = ("--claude-root", self.tmp / "claude", "--codex-root", self.tmp / "codex",
                "--proxy", proxy, "--opencode-db", v2)
        self.sync(*args, "--since", day)
        first = self.marks()
        self.sync(*args)
        self.assertEqual(self.mark("claude")["rows_seen"], 0)  # unchanged fingerprint still skips
        self.assertEqual(self.mark("claude", str(path)), first[("claude", str(path))])
        later = old + timedelta(minutes=1)
        with path.open("a") as f:
            f.write(json.dumps(self.claude_event("m2", iso(later))) + "\n")
        self.write_jsonl(codex, [{"type": "event_msg", "timestamp": iso(later),
            "payload": {"type": "token_count", "info": {
                "total_token_usage": {"input_tokens": 5},
                "last_token_usage": {"input_tokens": 5, "output_tokens": 1}}}}])
        with sqlite3.connect(proxy) as c:
            c.execute("insert into requests (id,started_at,backend,fresh_in) values (2,?,'go',2)", (iso(later),))
        with sqlite3.connect(v2) as c:
            c.execute("insert into session_message values (?,?,?,?,?,?,?)",
                      self.v2_row("v2", "openai", epoch_ms(later)))
        self.sync(*args)
        rows = self.rows()
        self.assertEqual({r["source"] for r in rows}, {"claude", "codex", "opencode", "opencode-v2"})
        self.assertEqual(len(rows), 7)
        for source, file in (("claude", path), ("codex", codex), ("opencode", proxy), ("opencode-v2", v2)):
            self.assertEqual(self.mark(source, str(file))["since_floor"], day)

    def test_pending_without_tokens_finalizes_and_unavailable_is_counted(self):
        old = epoch_ms(utcnow() - timedelta(hours=9))
        recent = epoch_ms(utcnow() - timedelta(minutes=1))
        pending = []
        for mid, tokens in (("absent", None), ("null", {"input": None, "output": None})):
            row = list(self.v2_row(mid, "openai", old, completed=False))
            data = json.loads(row[-1])
            if tokens is None:
                del data["tokens"]
            else:
                data["tokens"] = tokens
            row[-1] = json.dumps(data)
            pending.append(tuple(row))
        db = self.v2_db(pending + [self.v2_row("good", "openai", recent)])
        self.sync("--opencode-db", db)
        self.assertEqual([r["key"] for r in self.rows()], ["good"])
        self.assertEqual(self.mark("opencode-v2", str(db))["pending_ids"], ["absent", "null"])
        with sqlite3.connect(db) as c:
            for mid in ("absent", "null"):
                c.execute("update session_message set data=? where id=?",
                          (self.v2_row(mid, "openai", old)[-1], mid))
        self.sync("--opencode-db", db)
        self.assertEqual({r["key"] for r in self.rows()}, {"absent", "null", "good"})
        self.assertEqual(self.mark("opencode-v2", str(db))["pending_ids"], [])
        with sqlite3.connect(db) as c:
            for mid in ("deleted", "invalid"):
                c.execute("insert into session_message values (?,?,?,?,?,?,?)",
                          self.v2_row(mid, "openai", recent, completed=False))
        self.sync("--opencode-db", db)
        self.assertEqual(self.mark("opencode-v2", str(db))["pending_ids"], ["deleted", "invalid"])
        with sqlite3.connect(db) as c:
            c.execute("delete from session_message where id='deleted'")
            c.execute("update session_message set time_created=?,data=? where id='invalid'",
                      (old, self.v2_row("invalid", "openai", old, inp=-1)[-1]))
            c.execute("update session_message set time_created=? where id='good'", (recent + 1000,))
        self.sync("--opencode-db", db)
        self.assertEqual(self.mark("opencode-v2")["rejected"], 2)
        self.assertEqual(self.mark("opencode-v2", str(db))["pending_ids"], [])
        self.assertEqual({r["key"] for r in self.rows()}, {"absent", "null", "good"})

    def test_bad_counts_and_timestamps_are_redacted_with_healthy_controls(self):
        ts = iso(utcnow() - timedelta(minutes=1))
        ms = epoch_ms(utcnow() - timedelta(minutes=1))
        bad = [SECRET, True, float("inf"), float("nan"), -1, 10 ** 30]
        claude = [self.claude_event("good", ts)]
        claude += [self.claude_event("bad" + str(i), ts, input=v) for i, v in enumerate(bad)]
        claude += [self.claude_event("iterations" + str(i), ts, usage={"iterations": v})
                   for i, v in enumerate((1, SECRET, {"type": "advisor_message"}, [1]))]
        claude += [self.claude_event("time", 1e308),
                   self.claude_event("advisor", ts, usage={"iterations": [
                       {"type": "advisor_message", "input_tokens": SECRET}]})]
        path = self.claude_file("a.jsonl", claude)
        codex = []
        for i, v in enumerate([10] + bad):
            codex.append({"type": "event_msg", "timestamp": ts, "payload": {"type": "token_count",
                "info": {"total_token_usage": {"sequence": i},
                         "last_token_usage": {"input_tokens": v, "output_tokens": 1}}}})
        self.codex_file("c.jsonl", codex)
        proxy = self.proxy_db([dict(id=1, started_at=ts, backend="go", fresh_in=10),
                               dict(id=2, started_at=ts, backend="go", fresh_in=SECRET)])
        v2 = self.v2_db([self.v2_row("good", "openai", ms)] +
                        [self.v2_row("bad" + str(i), "openai", ms, inp=v) for i, v in enumerate(bad)] +
                        [self.v2_row("time", "openai", 1e308)])
        out = self.sync("--claude-root", self.tmp / "claude", "--codex-root", self.tmp / "codex",
                        "--proxy", proxy, "--opencode-db", v2, "--json")
        result = {r["source"]: r for r in json.loads(out)["sources"]}
        self.assertEqual({s: r["rejected"] for s, r in result.items()},
                         {"claude": 12, "codex": 6, "opencode": 1, "opencode-v2": 7,
                          "proxy-polls": 0, "codex-limits": 0, "claude-statusline": 0,
                          "antigravity-usage": 0})
        rows = self.rows()
        self.assertEqual(len(rows), 5)  # four healthy sources plus valid parent of bad advisor
        self.assertEqual({r["source"] for r in rows}, {"claude", "codex", "opencode", "opencode-v2"})
        self.assertEqual(set(result), set(SYNC_SOURCES))  # all eight sources report
        self.assertIn(SECRET, path.read_text())  # positive control for privacy scan
        self.assertNotIn(SECRET, json.dumps(rows) + out)
        self.assertNotIn(SECRET.encode(), self.db.read_bytes())

    def test_rejected_json_and_freshness_survive_skip_missing_and_error(self):
        ts = iso(utcnow() - timedelta(minutes=1))
        path = self.claude_file("a.jsonl", [self.claude_event("good", ts)])
        with path.open("a") as f:
            f.write("not-json\n")
        args = ("--claude-root", self.tmp / "claude", "--json")
        first = json.loads(self.sync(*args))["sources"][0]
        self.assertEqual((first["inserted"], first["rejected"], first["last_seen"]), (1, 1, ts))
        skipped = json.loads(self.sync(*args))["sources"][0]
        self.assertEqual((skipped["rejected"], skipped["last_seen"]), (0, ts))
        self.write_jsonl(path, [self.claude_event("older", iso(utcnow() - timedelta(hours=2)))])
        older = json.loads(self.sync(*args))["sources"][0]
        self.assertEqual(older["last_seen"], ts)
        self.assertEqual({r["key"] for r in self.rows()}, {"good:r1", "older:r1"})
        missing = json.loads(self.sync("--json"))["sources"][0]
        self.assertEqual((missing["status"], missing["last_seen"]), ("missing", ts))
        self.assertEqual(self.mark("claude")["last_seen"], ts)
        proxy = self.proxy_db([dict(id=1, started_at=ts, backend="go", fresh_in=1)])
        self.sync("--proxy", proxy)
        with sqlite3.connect(proxy) as c:
            c.execute("drop table requests")
        error = json.loads(self.sync("--proxy", proxy, "--json", expect=3))["sources"][2]
        self.assertEqual((error["status"], error["last_seen"]), ("error", ts))
        self.assertEqual(self.mark("opencode")["last_seen"], ts)

    def test_report_help_and_host_evidence_are_current(self):
        help_text = self.run_cli("report", "--help")
        self.assertIn("--stage", help_text)
        self.assertIn("proxy-only compatibility alias for agent", help_text)
        log = (SCRIPT.parent.parent / "ROUTER-LOG.md").read_text()
        row = next(line for line in log.splitlines() if "| Q120 U1:" in line)
        self.assertIn("host done-means PASS", row)
        self.assertIn("opencode-v2/openai 5576 rows", row)
        self.assertNotIn("BLOCKED_FOR_HOST_EXECUTION", row)
        self.assertIn("two syncs idempotent apart from live activity", row)


class QuotaSchema(Case):
    def test_quota_table_is_created_in_the_v2_migration_and_is_idempotent(self):
        self.run_cli("report")
        c = sqlite3.connect(self.db)
        try:
            self.assertEqual(c.execute("pragma user_version").fetchone()[0], 2)
            self.assertEqual([r[1] for r in c.execute("pragma table_info(quota)")],
                             ["source", "subscription", "window", "ts", "used_pct", "resets_at", "cap_usd"])
            self.assertEqual([r[1] for r in c.execute("pragma table_info(quota)") if r[5]],
                             ["source", "subscription", "window", "ts"])
            c.execute("drop table quota")
            c.commit()
        finally:
            c.close()
        self.run_cli("report")  # IF NOT EXISTS: an existing v2 database gains the table, version stays 2
        c = sqlite3.connect(self.db)
        try:
            self.assertEqual(c.execute("pragma user_version").fetchone()[0], 2)
            self.assertEqual(c.execute("select count(*) from sqlite_master where name='quota'").fetchone()[0], 1)
            for sql in ("insert into quota values ('s','s','day','t',1,null,null)",
                        "insert into quota values ('s','s','5h','t',-1,null,null)",
                        "insert into quota values ('s','s','5h','t',101,null,null)",
                        "insert into quota values ('s','s','5h','t',1,null,-1)"):
                with self.assertRaises(sqlite3.IntegrityError):
                    c.execute(sql)
        finally:
            c.close()

    def test_future_version_refusal_still_precedes_quota_creation(self):
        c = sqlite3.connect(self.db)
        c.execute(LEGACY_SCHEMA)
        c.execute("pragma user_version=3")
        c.commit()
        c.close()
        self.run_cli("report", expect=3)
        c = sqlite3.connect(self.db)
        try:
            self.assertEqual(c.execute("pragma user_version").fetchone()[0], 3)
            self.assertEqual(c.execute("select count(*) from sqlite_master where name='quota'").fetchone()[0], 0)
        finally:
            c.close()


class ProxyPolls(Case):
    def windows(self, pct, cap=None, reset=None):
        return {"usedPct": pct, "resetsAt": reset, "capUsd": cap}

    def test_both_backends_map_windows_and_keep_zero_and_cap(self):
        t = utcnow().replace(microsecond=0) - timedelta(minutes=5)
        ts, reset = iso(t), iso(t + timedelta(hours=5))
        proxy = self.polls_db([
            self.poll(1, "go", ts, {"fiveHour": self.windows(1, reset=reset),
                                    "weekly": self.windows(43, reset=reset),
                                    "monthly": self.windows(64, reset=reset)}),
            self.poll(2, "cc", ts, {"fiveHour": self.windows(0, 14, reset)}),
        ])
        out = self.table(self.sync("--proxy", proxy))
        self.assertEqual(out["proxy-polls"]["inserted"], "4")
        got = self.quota()
        self.assertEqual([(r["source"], r["subscription"], r["window"], r["used_pct"], r["cap_usd"])
                          for r in got],
                         [("proxy-polls", "opencode-cc", "5h", 0.0, 14.0),
                          ("proxy-polls", "opencode-go", "5h", 1.0, None),
                          ("proxy-polls", "opencode-go", "7d", 43.0, None),
                          ("proxy-polls", "opencode-go", "month", 64.0, None)])
        self.assertEqual({r["resets_at"] for r in got}, {reset})
        self.assertEqual({r["ts"] for r in got}, {ts})

    def test_failed_polls_are_coverage_and_one_bad_window_rejects_only_itself(self):
        t = utcnow().replace(microsecond=0) - timedelta(minutes=5)
        ts = iso(t)
        proxy = self.polls_db([
            self.poll(1, "go", ts, {"fiveHour": self.windows(9)}, ok=0),
            self.poll(2, "go", ts, {"fiveHour": self.windows("bad"), "weekly": self.windows(10),
                                    "monthly": self.windows(101)}),
            (3, "cc", ts, 1, "not-json " + SECRET, SECRET, SECRET, SECRET, SECRET),
        ])
        out = self.table(self.sync("--proxy", proxy))
        self.assertEqual(out["proxy-polls"]["inserted"], "1")
        mark = self.mark("proxy-polls")
        self.assertEqual(mark["rows_seen"], 3)
        self.assertEqual(mark["rejected"], 3)
        (row,) = self.quota()
        self.assertEqual((row["window"], row["used_pct"], row["subscription"]), ("7d", 10.0, "opencode-go"))

    def test_watermark_overlaps_and_keeps_both_backends(self):
        t = utcnow().replace(microsecond=0) - timedelta(hours=1)
        proxy = self.polls_db([
            self.poll(1, "go", iso(t), {"fiveHour": self.windows(1)}),
            self.poll(2, "cc", iso(t), {"fiveHour": self.windows(2)}),
        ])
        self.sync("--proxy", proxy)
        self.assertEqual(len(self.quota()), 2)
        later = t + timedelta(minutes=10)
        with sqlite3.connect(proxy) as c:
            c.execute("insert into usage_polls values (?,?,?,?,?,?,?,?,?)",
                      self.poll(3, "go", iso(later), {"fiveHour": self.windows(3)}))
        out = self.table(self.sync("--proxy", proxy))
        self.assertEqual((out["proxy-polls"]["inserted"], out["proxy-polls"]["unchanged"]), ("1", "2"))
        self.assertEqual(self.mark("proxy-polls", str(proxy))["watermark"], epoch_ms(later))

    def test_proxy_without_usage_polls_is_missing_not_an_error(self):
        out = self.table(self.sync("--proxy", self.proxy_db([])))
        self.assertEqual(out["proxy-polls"]["status"], "missing")
        self.assertEqual(out["opencode"]["status"], "empty")


class CodexLimits(Case):
    def test_window_minutes_map_and_epoch_seconds_become_utc(self):
        t = utcnow().replace(microsecond=0) - timedelta(minutes=5)
        resets = int((t + timedelta(hours=5)).timestamp())
        self.codex_file("r.jsonl", [self.codex_rate(iso(t), self.rate_limits(
            {"used_percent": 20, "window_minutes": 300, "resets_at": resets},
            {"used_percent": 40, "window_minutes": 10080, "resets_at": resets + 100}))])
        out = self.table(self.sync("--codex-root", self.tmp / "codex"))
        self.assertEqual(out["codex-limits"]["inserted"], "2")
        got = self.quota()
        self.assertEqual([(r["source"], r["subscription"], r["window"], r["used_pct"]) for r in got],
                         [("codex-limits", "openai", "5h", 20.0), ("codex-limits", "openai", "7d", 40.0)])
        self.assertEqual([r["resets_at"] for r in got],
                         [iso(datetime.fromtimestamp(resets, timezone.utc)),
                          iso(datetime.fromtimestamp(resets + 100, timezone.utc))])
        self.assertEqual(self.rows(), [])  # info=null: quota only, no token row

    def test_quota_is_independent_of_token_acceptance(self):
        t = utcnow().replace(microsecond=0) - timedelta(minutes=5)
        path = self.codex_file("r.jsonl", [self.codex_rate(
            iso(t), self.rate_limits({"used_percent": 20, "window_minutes": 300}))])
        self.sync("--codex-root", self.tmp / "codex")
        self.assertEqual(self.rows(), [])
        self.assertEqual(len(self.quota()), 1)
        with path.open("a") as f:
            f.write(json.dumps(self.codex_rate(iso(t + timedelta(seconds=1)), self.rate_limits(
                {"used_percent": 21, "window_minutes": 300}), info="usage")) + "\n")
        out = self.table(self.sync("--codex-root", self.tmp / "codex"))
        self.assertEqual(out["codex-limits"]["inserted"], "1")
        self.assertEqual(len(self.rows()), 1)  # positive control: accepted tokens still land
        self.assertEqual(len(self.quota()), 2)

    def test_unsupported_window_is_skipped_with_a_supported_control(self):
        t = utcnow().replace(microsecond=0) - timedelta(minutes=5)
        self.codex_file("r.jsonl", [self.codex_rate(iso(t), self.rate_limits(
            {"used_percent": 50, "window_minutes": 60},
            {"used_percent": 30, "window_minutes": 10080}))])
        out = self.table(self.sync("--codex-root", self.tmp / "codex"))
        self.assertEqual(out["codex-limits"]["inserted"], "1")
        self.assertEqual([(r["window"], r["used_pct"]) for r in self.quota()], [("7d", 30.0)])


class Statusline(Case):
    def test_last_rendered_line_yields_two_rows_keyed_by_mtime(self):
        t = utcnow().replace(microsecond=123000) - timedelta(minutes=3)
        p = self.statusline("s1.txt", SECRET + " 2%\n" + self.status_line("2", "10"), t)
        out = self.table(self.sync())
        self.assertEqual(out["claude-statusline"]["inserted"], "2")
        got = self.quota()
        mt = datetime.fromtimestamp(p.stat().st_mtime, timezone.utc)
        expected = iso(mt)
        self.assertEqual([(r["source"], r["subscription"], r["window"], r["used_pct"], r["resets_at"])
                          for r in got],
                         [("claude-statusline", "claude", "5h", 2.0, iso(mt + timedelta(hours=2 + 1))),
                          ("claude-statusline", "claude", "7d", 10.0, iso(mt + timedelta(days=3, hours=1)))])
        self.assertEqual({r["ts"] for r in got}, {expected})
        again = self.table(self.sync())
        self.assertEqual((again["claude-statusline"]["inserted"],
                          again["claude-statusline"]["unchanged"]), ("0", "2"))
        self.assertEqual(self.quota(), got)

    def test_reset_durations_are_stored_and_a_line_without_a_reset_still_imports(self):
        t = utcnow().replace(microsecond=0) - timedelta(minutes=3)
        self.statusline("a.txt", "session 26%, resets in 1h 29m \u00b7 week 10%, resets in 6d 13h\n", t)
        self.sync()
        self.assertEqual({r["window"]: r["resets_at"] for r in self.quota()},
                         {"5h": iso(t + timedelta(hours=1, minutes=29 + 1)), "7d": iso(t + timedelta(days=6, hours=13 + 1))})
        self.statusline("a.txt", "session 5% \u00b7 week 3%\n", t + timedelta(minutes=1))
        self.statusline("b.txt", "session 9%, resets in 1h \u00b7 week 4%\n", t + timedelta(minutes=2))
        self.sync()
        got = {(r["ts"], r["window"]): (r["used_pct"], r["resets_at"]) for r in self.quota()}
        self.assertEqual(got[(iso(t + timedelta(minutes=1)), "7d")], (3.0, None))
        self.assertEqual(got[(iso(t + timedelta(minutes=2)), "5h")], (9.0, iso(t + timedelta(minutes=62 + 60))))
        self.assertEqual(got[(iso(t + timedelta(minutes=2)), "7d")], (4.0, None))

    def test_multi_stamp_conflicts_resolve_to_the_maximum_with_unknown_reset(self):
        t = utcnow().replace(microsecond=0) - timedelta(minutes=3)
        self.statusline("a.txt", self.status_line("2", "10"), t)
        self.statusline("b.txt", self.status_line("5", "4"), t)
        self.sync()
        self.assertEqual([(r["window"], r["used_pct"], r["resets_at"]) for r in self.quota()],
                         [("5h", 5.0, iso(t + timedelta(hours=2 + 1))), ("7d", 10.0, iso(t + timedelta(days=3, hours=1)))])

    def test_zero_is_valid_and_malformed_or_out_of_range_samples_are_skipped(self):
        t = utcnow().replace(microsecond=0) - timedelta(minutes=3)
        self.statusline("a.txt", self.status_line("0", "0", "0m", "0m"), t)
        self.statusline("b.txt", self.status_line("101", "10"), t)
        self.statusline("c.txt", "session 2%, resets in 2h\n", t)
        self.statusline("d.txt", self.status_line("-1", "10"), t)
        out = self.table(self.sync())
        self.assertEqual(out["claude-statusline"]["inserted"], "2")
        mark = self.mark("claude-statusline")
        self.assertEqual((mark["rows_seen"], mark["rejected"]), (4, 3))
        self.assertEqual([(r["window"], r["used_pct"]) for r in self.quota()],
                         [("5h", 0.0), ("7d", 0.0)])

    def test_statusline_root_is_read_only_and_missing_root_is_not_created(self):
        t = utcnow().replace(microsecond=0) - timedelta(minutes=3)
        p = self.statusline("a.txt", self.status_line("2", "10"), t)
        before = (sorted(os.listdir(p.parent)), {q.name: q.read_bytes() for q in p.parent.iterdir()})
        self.sync()
        after = (sorted(os.listdir(p.parent)), {q.name: q.read_bytes() for q in p.parent.iterdir()})
        self.assertEqual(after, before)
        fresh = self.tmp / "fresh-statusline"
        out = self.table(self.sync("--statusline-root", fresh))
        self.assertEqual(out["claude-statusline"]["status"], "missing")
        self.assertFalse(fresh.exists())


AGY_SAMPLE = {
    "conversation_id": "", "status": "SUCCESS", "response": "...", "duration_seconds": 0, "num_turns": 0,
    "usage": {"input_tokens": 0, "output_tokens": 0},
    "command": {"name": "usage", "data": {"description": "...", "groups": [
        {"name": "Gemini Models", "description": "Models within this group: Gemini 4 Neon", "buckets": [
            {"id": "gemini-weekly", "name": "Weekly Limit Remaining", "window": "weekly",
             "remaining_fraction": 0.9727614521980286, "reset_time": "2026-12-11T06:23:23Z"},
            {"id": "gemini-5h", "name": "Five Hour Limit Remaining", "window": "5h",
             "remaining_fraction": 0.94985032081604, "reset_time": "2026-12-04T21:18:26Z"}]},
        {"name": "Claude and GPT models", "description": "Models within this group: Claude Opus 5.5",
         "buckets": [
            {"id": "3p-weekly", "name": "Weekly Limit Remaining", "window": "weekly",
             "remaining_fraction": 1, "reset_time": "1970-01-01T00:00:00Z"},
            {"id": "3p-5h", "name": "Five Hour Limit Remaining", "window": "5h",
             "remaining_fraction": 1, "reset_time": "1970-01-01T00:00:00Z"}]}]}}}


def agy_doc(*buckets, status="SUCCESS"):
    return {"status": status, "command": {"name": "usage", "data": {"groups": [
        {"name": "g", "buckets": list(buckets)}]}}}


def agy_bucket(bid="gemini-5h", window="5h", fraction=0.5, reset="2026-12-04T21:18:26Z"):
    return {"id": bid, "window": window, "remaining_fraction": fraction, "reset_time": reset}


class AntigravityUsage(Case):
    ARGV = ["-p", "/usage", "--output-format", "json"]

    def fake_agy(self, stdout=None, code=0, sleep=0, mode=0o755):
        """A fake agy that records its argv; stdout is written verbatim (a dict is dumped as JSON)."""
        out = stdout if isinstance(stdout, str) else json.dumps(AGY_SAMPLE if stdout is None else stdout)
        (self.tmp / "agy-out.txt").write_text(out)
        path = self.tmp / "agy"
        path.write_text(f"#!{sys.executable}\n"
                        "import json, pathlib, sys, time\n"
                        "d = pathlib.Path(__file__).parent\n"
                        "(d / 'agy-argv.json').write_text(json.dumps(sys.argv))\n"
                        f"time.sleep({sleep})\n"
                        "sys.stdout.write((d / 'agy-out.txt').read_text())\n"
                        f"sys.exit({code})\n")
        path.chmod(mode)
        return path

    def agy_sync(self, agy, *extra, expect=0):
        out = self.sync("--agy", agy, "--json", *extra, expect=expect)
        return {r["source"]: r for r in json.loads(out)["sources"]}["antigravity-usage"]

    def agy_rows(self):
        return [(r["subscription"], r["window"], r["used_pct"], r["resets_at"], r["source"], r["cap_usd"])
                for r in self.quota("select * from quota where source='antigravity-usage'"
                                    " order by subscription, window")]

    def test_real_sample_yields_four_rows(self):
        out = self.agy_sync(self.fake_agy())
        self.assertEqual((out["status"], out["inserted"], out["rejected"]), ("ok", 4, 0))
        self.assertEqual(self.agy_rows(), [
            ("antigravity", "5h", 5.01, "2026-12-04T21:18:26.000Z", "antigravity-usage", None),
            ("antigravity", "7d", 2.72, "2026-12-11T06:23:23.000Z", "antigravity-usage", None),
            ("antigravity-3p", "5h", 0.0, None, "antigravity-usage", None),
            ("antigravity-3p", "7d", 0.0, None, "antigravity-usage", None)])
        self.assertEqual(len({r["ts"] for r in self.quota()}), 1)  # one sync time for the whole run
        again = self.agy_sync(self.fake_agy())
        self.assertEqual(again["status"], "ok")

    def test_fake_receives_exactly_the_five_element_argv(self):
        self.assertFalse((self.tmp / "agy-argv.json").exists())  # positive control: absent before the run
        self.agy_sync(self.fake_agy())
        argv = json.loads((self.tmp / "agy-argv.json").read_text())
        self.assertEqual(len(argv), 5)
        self.assertEqual(argv[1:], self.ARGV)
        self.assertEqual(Path(argv[0]), self.tmp / "agy")

    def test_rollup_shows_antigravity_five_hour_and_weekly_use(self):
        self.agy_sync(self.fake_agy())
        from zoneinfo import ZoneInfo
        today = datetime.now(ZoneInfo("Europe/London")).date().isoformat()
        doc = json.loads(self.run_cli("rollup", "--from", today, "--to", today, "--json"))
        quota = doc["period"]["quota"]["antigravity"]
        self.assertEqual((quota["5h"]["max_used_pct"], quota["7d"]["max_used_pct"]), (5.01, 2.72))
        self.assertEqual(doc["period"]["quota"]["antigravity-3p"]["5h"]["max_used_pct"], 0.0)
        cov = {c["source"]: c for c in doc["coverage"]}["antigravity-usage"]
        self.assertEqual((cov["status"], cov["capabilities"]), ("ok", ["quota"]))

    def test_missing_or_non_executable_binary_is_missing_and_isolated(self):
        t = utcnow() - timedelta(hours=1)
        self.claude_file("a.jsonl", [self.claude_event("m1", iso(t))])
        for agy in (self.tmp / "none-agy", self.fake_agy(mode=0o644)):
            out = self.table(self.sync("--claude-root", self.tmp / "claude", "--agy", agy))
            self.assertEqual(out["antigravity-usage"]["status"], "missing")
            self.assertEqual(out["claude"]["status"], "ok")
        self.assertEqual(self.agy_rows(), [])

    def test_failures_are_errors_and_other_sources_still_report(self):
        t = utcnow() - timedelta(hours=1)
        self.claude_file("a.jsonl", [self.claude_event("m1", iso(t))])
        cases = {"non-zero exit": self.fake_agy(code=1),
                 "bad json": self.fake_agy(stdout="not json " + SECRET),
                 "status not SUCCESS": self.fake_agy(stdout=agy_doc(agy_bucket(), status="ERROR")),
                 "no groups": self.fake_agy(stdout={"status": "SUCCESS", "command": {}})}
        for label, agy in cases.items():
            with self.subTest(label):
                p = self.run_proc("sync", "--claude-root", self.tmp / "claude",
                                  "--codex-root", self.tmp / "none-codex", "--proxy", self.tmp / "none-proxy.sqlite",
                                  "--opencode-db", self.tmp / "none-v2.db",
                                  "--statusline-root", self.tmp / "statusline", "--agy", agy)
                self.assertEqual(p.returncode, 3, p.stdout + p.stderr)
                out = self.table(p.stdout)
                self.assertEqual(out["antigravity-usage"]["status"], "error")
                self.assertEqual(out["claude"]["status"], "ok")
                self.assertEqual(out["codex"]["status"], "missing")
                self.assertNotIn(SECRET, p.stdout + p.stderr)
        self.assertEqual(self.agy_rows(), [])
        self.fake_agy(stdout="not json " + SECRET)  # positive control: the secret was on agy's stdout
        self.assertIn(SECRET, (self.tmp / "agy-out.txt").read_text())

    def test_timeout_is_an_error_and_other_sources_still_report(self):
        spec = importlib.util.spec_from_file_location("usage_ledger_under_test", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        t = utcnow() - timedelta(hours=1)
        self.claude_file("a.jsonl", [self.claude_event("m1", iso(t))])
        args = ["sync", "--claude-root", str(self.tmp / "claude"), "--codex-root", str(self.tmp / "none-codex"),
                "--proxy", str(self.tmp / "none-proxy.sqlite"), "--opencode-db", str(self.tmp / "none-v2.db"),
                "--statusline-root", str(self.tmp / "statusline"), "--json"]
        for sleep, expected in ((30, "error"), (0, "ok")):  # the fast run proves the probe can pass
            agy = self.fake_agy(sleep=sleep)
            buf = io.StringIO()
            with mock.patch.dict(os.environ, {"USAGE_LEDGER_DB": str(self.db)}), \
                    mock.patch.object(mod, "AGY_TIMEOUT_S", 1), \
                    contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                code = mod.main(args + ["--agy", str(agy)])
            result = {r["source"]: r["status"] for r in json.loads(buf.getvalue())["sources"]}
            self.assertEqual(result["antigravity-usage"], expected)
            self.assertEqual(result["claude"], "ok")
            self.assertEqual(code, 3 if expected == "error" else 0)

    def test_unknown_id_unknown_window_and_bad_fractions_are_rejected(self):
        doc = agy_doc(agy_bucket(),  # positive control: one valid bucket is stored
                      agy_bucket(bid="other-5h"), agy_bucket(window="monthly"),
                      agy_bucket(bid="gemini-weekly", window="weekly", fraction=1.5),
                      agy_bucket(bid="3p-5h", fraction=True), agy_bucket(bid="3p-weekly", window="weekly",
                                                                           fraction=float("nan")))
        out = self.agy_sync(self.fake_agy(stdout=doc))
        self.assertEqual((out["status"], out["inserted"], out["rejected"]), ("ok", 1, 5))
        self.assertEqual(self.agy_rows(), [("antigravity", "5h", 50.0, "2026-12-04T21:18:26.000Z",
                                            "antigravity-usage", None)])
        self.assertIn("NaN", (self.tmp / "agy-out.txt").read_text())  # the NaN really reached the script

    def test_huge_fraction_and_duplicate_window_are_rejected(self):
        doc = agy_doc(agy_bucket(bid="3p-5h"),  # positive control: stored
                      agy_bucket(bid="gemini-a", fraction=0.2), agy_bucket(bid="gemini-b", fraction=0.9))
        huge = json.dumps(agy_doc(agy_bucket(bid="3p-5h"), agy_bucket(bid="gemini-weekly", window="weekly",
                                                                      fraction=7))).replace(": 7,", ": " + "9" * 401 + ",")
        out = self.agy_sync(self.fake_agy(stdout=doc))
        self.assertEqual((out["status"], out["inserted"], out["rejected"]), ("ok", 1, 2))
        self.assertEqual([r[:2] for r in self.agy_rows()], [("antigravity-3p", "5h")])
        three = agy_doc(agy_bucket(bid="3p-5h"), *(agy_bucket(bid=f"gemini-{i}", fraction=0.1 * i) for i in (1, 2, 3)))
        out = self.agy_sync(self.fake_agy(stdout=three))
        self.assertEqual((out["status"], out["rejected"]), ("ok", 3))
        out = self.agy_sync(self.fake_agy(stdout=huge))
        self.assertIn("9" * 401, (self.tmp / "agy-out.txt").read_text())  # the huge integer reached the script
        self.assertEqual((out["status"], out["rejected"]), ("ok", 1))

    def test_bad_bucket_containers_are_errors(self):
        for groups in ([], [{"name": "g", "buckets": {}}], [{"name": "g", "buckets": ""}],
                       [{"name": "g", "buckets": {"gemini-5h": 1}}], [{"name": "g", "buckets": []}]):
            doc = {"status": "SUCCESS", "command": {"data": {"groups": groups}}}
            self.assertEqual(self.agy_sync(self.fake_agy(stdout=doc), expect=3)["status"], "error", groups)

    def test_relative_agy_path_runs_the_checked_file(self):
        self.fake_agy()
        e = {**os.environ, "USAGE_LEDGER_DB": str(self.db), "PATH": "/usr/bin:/bin"}
        p = subprocess.run([sys.executable, str(SCRIPT), "sync", "--claude-root", "none", "--codex-root", "none",
                            "--proxy", "none", "--opencode-db", "none", "--statusline-root", "none",
                            "--agy", "agy", "--json"], capture_output=True, text=True, env=e, cwd=self.tmp)
        status = {r["source"]: r for r in json.loads(p.stdout)["sources"]}["antigravity-usage"]["status"]
        self.assertEqual(status, "ok", p.stderr)
        self.assertEqual(Path(json.loads((self.tmp / "agy-argv.json").read_text())[0]), self.tmp / "agy")

    def test_dotdot_through_a_symlink_runs_the_kernel_resolved_file(self):
        agy = self.fake_agy()
        (self.tmp / "v1" / "bin").mkdir(parents=True)
        agy.rename(self.tmp / "v1" / "agy")
        (self.tmp / "v1" / "agy-out.txt").write_text((self.tmp / "agy-out.txt").read_text())
        (self.tmp / "link").symlink_to(self.tmp / "v1" / "bin")
        self.assertFalse((self.tmp / "agy").exists())  # a lexical fold of link/.. finds nothing
        out = self.agy_sync(f"{self.tmp}/link/../agy")
        self.assertEqual((out["status"], out["inserted"]), ("ok", 4))

    def test_default_agy_flag_is_documented(self):
        p = self.run_proc("sync", "--help")
        self.assertIn("--agy", p.stdout)


class QuotaPrivacy(Case):
    def test_secret_in_quota_metadata_never_reaches_the_ledger_or_output(self):
        t = utcnow().replace(microsecond=0) - timedelta(minutes=3)
        ts = iso(t)
        windows = {"fiveHour": {"usedPct": 1, "note": SECRET}, "problems": SECRET,
                   "error": SECRET, "account": SECRET}
        proxy = self.polls_db([self.poll(1, "go", ts, windows),
                               (2, "cc", ts, 0, SECRET, SECRET, SECRET, SECRET, SECRET)])
        path = self.statusline("s.txt", SECRET + "\n" + self.status_line("2", "10"), t)
        self.codex_file("r.jsonl", [self.codex_rate(ts, self.rate_limits(
            {"used_percent": 20, "window_minutes": 300, "note": SECRET}))])
        procs = [
            self.run_proc("sync", "--claude-root", self.tmp / "none-claude",
                          "--codex-root", self.tmp / "codex", "--proxy", proxy,
                          "--opencode-db", self.tmp / "none-v2.db",
                          "--statusline-root", self.tmp / "statusline"),
            self.run_proc("report"),
        ]
        self.assertTrue(all(p.returncode == 0 for p in procs), [(p.returncode, p.stderr) for p in procs])
        self.assertEqual({r["source"] for r in self.quota()},
                         {"proxy-polls", "codex-limits", "claude-statusline"})  # ingestion happened
        self.assertIn(SECRET, path.read_text())  # positive controls: the secret exists at the source
        self.assertIn(SECRET, proxy.read_bytes().decode("utf-8", "replace"))
        for p in procs:
            self.assertNotIn(SECRET, p.stdout)
            self.assertNotIn(SECRET, p.stderr)
        for f in glob.glob(str(self.db) + "*"):
            self.assertNotIn(SECRET.encode(), Path(f).read_bytes())


class Templates(Case):
    ROOT = SCRIPT.parent.parent

    def check_service(self, text):
        lines = [line.strip() for line in text.splitlines()]
        for line in ("Type=oneshot",
                     "ExecStart=/usr/bin/python3 %h/ai-workspace/workflow_optimisation-main/"
                     "scripts/usage_ledger.py sync",
                     "Environment=USAGE_LEDGER_DB=%h/.local/state/usage-ledger/ledger.sqlite",
                     "UMask=0077"):
            self.assertIn(line, lines)
        lowered = [line.lower() for line in lines]
        for forbidden in ("network", "restart", "requires="):
            self.assertNotIn(forbidden, " ".join(lowered))

    def check_timer(self, text):
        lines = [line.strip() for line in text.splitlines()]
        for line in ("OnBootSec=2min", "OnUnitActiveSec=10min", "Unit=usage-ledger-sync.service"):
            self.assertIn(line, lines)

    def test_service_is_a_restricted_oneshot_at_the_stable_checkout(self):
        text = (self.ROOT / "docs/systemd/usage-ledger-sync.service.template").read_text()
        self.check_service(text)
        with self.assertRaises(AssertionError):
            self.check_service(text.replace("UMask=0077", "UMask=0022"))
        with self.assertRaises(AssertionError):
            self.check_service(text.replace("Type=oneshot", "Type=simple"))

    def test_timer_boots_after_two_minutes_and_runs_every_ten(self):
        text = (self.ROOT / "docs/systemd/usage-ledger-sync.timer.template").read_text()
        self.check_timer(text)
        with self.assertRaises(AssertionError):
            self.check_timer(text.replace("OnUnitActiveSec=10min", "OnUnitActiveSec=9min"))
        with self.assertRaises(AssertionError):
            self.check_timer(text.replace("Unit=usage-ledger-sync.service", "Unit=other.service"))


ROLLUP_HEADER = ["row_type", "date", "subscription", "tier", "calls", "input", "output",
                 "cache_read", "cache_write", "cost_usd", "cost_observed_calls", "window",
                 "sample_count", "max_used_pct", "observed_increase_pct",
                 "comparable_delta_count", "source", "status", "last_seen", "capabilities"]
ROLLUP_GROUPS = ["antigravity", "claude", "deepseek", "google-api", "openai",
                 "opencode-cc", "opencode-go", "typesafe"]


class Rollup(Case):
    def seed(self, usage=(), quota=()):
        self.run_cli("report")  # create and migrate the v2 ledger
        c = sqlite3.connect(self.db)
        for i, r in enumerate(usage):
            row = {"source": "manual", "key": f"k{i}", "ts": "2026-11-04T10:00:00.000Z",
                   "subscription": "claude", "tier": None, "kind": "usage", "session": None,
                   "model": None, "project": None, "stage": None, "calls": 1, "input": 0,
                   "output": 0, "cache_read": 0, "cache_write": 0, "agent": None,
                   "cost_usd": None, **r}
            c.execute("insert into usage (source,key,ts,subscription,tier,kind,session,model,project,"
                      "stage,calls,input,output,cache_read,cache_write,agent,cost_usd) values "
                      "(:source,:key,:ts,:subscription,:tier,:kind,:session,:model,:project,"
                      ":stage,:calls,:input,:output,:cache_read,:cache_write,:agent,:cost_usd)", row)
        for r in quota:
            row = {"source": "proxy-polls", "subscription": "opencode-go", "window": "7d",
                   "ts": "2026-11-04T10:00:00.000Z", "used_pct": 0.0, "resets_at": None,
                   "cap_usd": None, **r}
            c.execute("insert into quota values (:source,:subscription,:window,:ts,:used_pct,"
                      ":resets_at,:cap_usd)", row)
        c.commit()
        c.close()

    def rollup(self, frm="2026-11-04", to="2026-11-05", *extra, expect=0):
        return self.run_cli("rollup", "--from", frm, "--to", to, *extra, expect=expect)

    def test_dates_validate_before_any_database_is_touched(self):
        self.run_cli("report")
        before = self.db.read_bytes()
        for frm, to in (("2026-11-05", "2026-11-04"), ("not-a-date", "2026-11-05"),
                        ("2026-11-04", "2026-13-01")):
            self.run_cli("rollup", "--from", frm, "--to", to, expect=2)
            self.assertEqual(self.db.read_bytes(), before)
        self.run_cli("rollup", "--from", "2026-11-04", expect=2)  # --to is required
        self.db.unlink()
        self.run_cli("rollup", "--from", "2026-11-05", "--to", "2026-11-04", expect=2)
        self.run_cli("rollup", "--from", "2026-11-04", "--to", "2026-11-05", "--md", expect=2)
        self.assertFalse(self.db.exists())  # neither invalid run created the database
        self.rollup()  # positive control: a valid range still works

    def test_non_padded_dates_are_rejected_before_any_database_is_touched(self):
        for frm, to in (("2026-1-4", "2026-11-05"), ("2026-11-04", "2026-1-5")):
            p = self.run_proc("rollup", "--from", frm, "--to", to)
            self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
            self.assertIn("usage_ledger: rollup", p.stderr)
        self.assertFalse(self.db.exists())  # shape is checked before connect()/migrate
        self.rollup("2026-01-04", "2026-01-05")  # positive control: zero-padded shape works

    def test_upper_bound_overflow_is_rejected_before_connect(self):
        p = self.run_proc("rollup", "--from", "2026-11-04", "--to", "9999-12-31")
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn("usage_ledger: rollup", p.stderr)
        self.assertFalse(self.db.exists())  # never created or migrated
        self.run_cli("report")
        before = self.db.read_bytes()
        self.run_cli("rollup", "--from", "2026-11-04", "--to", "9999-12-31", expect=2)
        self.assertEqual(self.db.read_bytes(), before)  # existing ledger unmodified
        self.rollup()  # positive control

    def test_span_cap_is_366_inclusive_days_before_connect(self):
        doc = json.loads(self.rollup("2025-01-01", "2026-01-01", "--json"))
        self.assertEqual(len(doc["days"]), 366)  # positive control reaches the read-only path
        self.db.unlink()
        p = self.run_proc("rollup", "--from", "2025-01-01", "--to", "2026-01-02")
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn("usage_ledger: rollup", p.stderr)
        self.assertFalse(self.db.exists())  # absent ledger never created
        self.run_cli("report")
        before = self.db.read_bytes()
        self.run_cli("rollup", "--from", "2025-01-01", "--to", "2026-01-02", expect=2)
        self.assertEqual(self.db.read_bytes(), before)  # existing ledger unmodified

    def test_usage_totals_tiers_cost_coverage_and_manual_attribution(self):
        self.seed([
            dict(subscription="opencode-go", tier="5", ts="2026-11-04T10:00:00.000Z",
                 input=10, output=4, cache_read=3, cache_write=2),
            dict(subscription="opencode-go", tier="5", ts="2026-11-04T11:00:00.000Z",
                 input=5, output=6, cache_read=1),
            dict(source="opencode-v2", subscription="google", ts="2026-11-04T10:00:00.000Z",
                 input=1, cost_usd=0.25),
            dict(source="opencode-v2", subscription="google", ts="2026-11-04T10:01:00.000Z",
                 input=2, cost_usd=0.0),
            dict(source="opencode-v2", subscription="google", ts="2026-11-04T10:02:00.000Z",
                 input=3),
            dict(subscription="google", kind="antigravity", calls=3, ts="2026-11-04T12:00:00.000Z"),
            dict(subscription="google", kind="usage", ts="2026-11-04T12:01:00.000Z"),
        ])
        doc = json.loads(self.rollup("2026-11-04", "2026-11-04", "--json"))
        day, period = doc["days"][0], doc["period"]
        self.assertEqual(day["date"], "2026-11-04")
        go = day["usage"]["opencode-go"]
        self.assertEqual((go["calls"], go["input"], go["output"], go["cache_read"],
                          go["cache_write"]), (2, 15, 10, 4, 2))
        self.assertIsNone(go["cost_usd"])
        self.assertEqual(go["cost_observed_calls"], 0)
        self.assertEqual(go["tiers"], [{"tier": "5", "calls": 2, "input": 15, "output": 10,
                                        "cache_read": 4, "cache_write": 2, "cost_usd": None,
                                        "cost_observed_calls": 0}])
        api = day["usage"]["google-api"]
        self.assertEqual((api["calls"], api["cost_usd"], api["cost_observed_calls"]),
                         (3, 0.25, 2))  # observed zero counted: 2 of 3 rows carry cost
        self.assertEqual(day["usage"]["antigravity"]["calls"], 3)
        self.assertEqual(day["usage"]["manual-google"]["calls"], 1)
        absent = day["usage"]["openai"]  # positive control for known-absent groups
        self.assertEqual((absent["status"], absent["calls"], absent["cost_usd"], absent["tiers"]),
                         ("no_rows", None, None, []))
        self.assertEqual(period["usage"]["opencode-go"], go)
        self.assertEqual(period["label"], None)

    def test_quota_anchor_deltas_peaks_and_day_max(self):
        reset = "2026-11-08T00:00:00.000Z"
        self.seed(quota=[
            dict(ts="2026-11-03T10:00:00.000Z", used_pct=10.0, resets_at=reset),
            dict(ts="2026-11-04T10:00:00.000Z", used_pct=20.0, resets_at=reset),
            dict(ts="2026-11-04T11:00:00.000Z", used_pct=18.0, resets_at=reset),
            dict(ts="2026-11-04T12:00:00.000Z", used_pct=25.0, resets_at=reset),
        ])
        q = json.loads(self.rollup("2026-11-04", "2026-11-04", "--json"))["days"][0]["quota"]["opencode-go"]["7d"]
        self.assertEqual((q["sample_count"], q["max_used_pct"], q["observed_increase_pct"],
                          q["comparable_delta_count"]), (3, 25.0, 17.0, 3))
        self.assertEqual(q["reset_peaks"], [{"resets_at": reset, "max_used_pct": 25.0}])

    def test_first_sample_is_unknown_and_resets_never_bridge(self):
        r2, r1 = "2026-11-09T00:00:00.000Z", "2026-11-16T00:00:00.000Z"
        self.seed(quota=[dict(ts="2026-11-05T09:00:00.000Z", used_pct=25.0, resets_at=r1),
                         dict(ts="2026-11-05T10:00:00.000Z", used_pct=3.0, resets_at=r2)])
        q = json.loads(self.rollup("2026-11-05", "2026-11-05", "--json"))["days"][0]["quota"]["opencode-go"]["7d"]
        self.assertEqual((q["observed_increase_pct"], q["comparable_delta_count"]), (None, 0))
        with sqlite3.connect(self.db) as c:
            c.execute("insert into quota values ('proxy-polls','opencode-go','7d',?,8.0,?,null)",
                      ("2026-11-05T11:00:00.000Z", r2))
        q = json.loads(self.rollup("2026-11-05", "2026-11-05", "--json"))["days"][0]["quota"]["opencode-go"]["7d"]
        self.assertEqual((q["observed_increase_pct"], q["comparable_delta_count"]), (5.0, 1))
        self.assertEqual(q["reset_peaks"], [{"resets_at": r2, "max_used_pct": 8.0},
                                            {"resets_at": r1, "max_used_pct": 25.0}])

    def test_claude_reset_estimates_of_one_cycle_are_one_peak(self):
        def line(ts, pct, resets_at, window="7d"):
            return dict(source="claude-statusline", subscription="claude", window=window,
                        ts=ts, used_pct=pct, resets_at=resets_at)
        self.seed(quota=[
            line("2026-11-04T10:05:00.000Z", 20.0, "2026-11-06T14:05:00.000Z"),
            line("2026-11-04T10:15:00.000Z", 25.0, "2026-11-06T14:15:00.000Z"),
            line("2026-11-04T10:20:00.000Z", 21.0, "2026-11-06T14:20:00.000Z"),  # an idle session, late value
            line("2026-11-04T10:25:00.000Z", 26.0, "2026-11-06T14:25:00.000Z"),
            line("2026-11-06T20:00:00.000Z", 1.0, "2026-11-13T14:00:00.000Z"),
            line("2026-11-06T20:10:00.000Z", 3.0, "2026-11-13T13:10:00.000Z"),
            # Exact provider resets stay separate, also when they are near each other.
            dict(ts="2026-11-04T10:05:00.000Z", used_pct=20.0, resets_at="2026-11-06T14:05:00.000Z"),
            dict(ts="2026-11-04T10:15:00.000Z", used_pct=25.0, resets_at="2026-11-06T14:15:00.000Z")])
        quota = json.loads(self.rollup("2026-11-04", "2026-11-06", "--json"))["period"]["quota"]
        claude, exact = quota["claude"]["7d"], quota["opencode-go"]["7d"]
        self.assertEqual((claude["observed_increase_pct"], claude["comparable_delta_count"]), (8.0, 4))
        self.assertEqual(claude["reset_peaks"],
                         [{"resets_at": "2026-11-06T14:05:00.000Z", "max_used_pct": 26.0},
                          {"resets_at": "2026-11-13T13:10:00.000Z", "max_used_pct": 3.0}])
        self.assertEqual((exact["observed_increase_pct"], len(exact["reset_peaks"])), (None, 2))

    def test_zero_sample_and_unknown_reset_are_not_missing(self):
        self.seed(quota=[
            dict(ts="2026-11-04T09:00:00.000Z", used_pct=0.0,
                 resets_at="2026-11-08T00:00:00.000Z"),
            dict(source="claude-statusline", subscription="claude", window="5h",
                 ts="2026-11-04T09:00:00.000Z", used_pct=40.0),
            dict(source="claude-statusline", subscription="claude", window="5h",
                 ts="2026-11-04T10:00:00.000Z", used_pct=45.0)])
        quota = json.loads(self.rollup("2026-11-04", "2026-11-04", "--json"))["days"][0]["quota"]
        zero = quota["opencode-go"]["7d"]
        self.assertEqual((zero["sample_count"], zero["max_used_pct"],
                          zero["observed_increase_pct"], zero["comparable_delta_count"]),
                         (1, 0.0, None, 0))  # zero is observed, not consumed-zero
        missing = quota["opencode-go"]["5h"]
        self.assertEqual((missing["sample_count"], missing["max_used_pct"]), (0, None))
        claude = quota["claude"]["5h"]  # unknown reset: max measured, never an increase
        self.assertEqual((claude["sample_count"], claude["max_used_pct"],
                          claude["observed_increase_pct"], claude["comparable_delta_count"],
                          claude["reset_peaks"]), (2, 45.0, None, 0, []))

    def test_json_shape_is_sorted_and_baseline_label_needs_seven_local_days(self):
        self.seed([dict(ts="2026-11-04T10:00:00.000Z", subscription="claude", input=1)])
        doc = json.loads(self.rollup("2026-11-04", "2026-11-10", "--json"))
        self.assertEqual((doc["schema_version"], doc["timezone"], doc["from"], doc["to"]),
                         (2, "Europe/London", "2026-11-04", "2026-11-10"))
        self.assertEqual([d["date"] for d in doc["days"]],
                         ["2026-11-04", "2026-11-05", "2026-11-06", "2026-11-07",
                          "2026-11-08", "2026-11-09", "2026-11-10"])
        self.assertEqual(doc["period"]["label"], "baseline week")
        self.assertEqual((doc["period"]["from"], doc["period"]["to"]),
                         ("2026-11-04", "2026-11-10"))
        self.assertEqual(list(doc["days"][0]["usage"]), ROLLUP_GROUPS)  # sorted group labels
        self.assertEqual(list(doc["days"][0]["usage"]["claude"]),
                         ["status", "calls", "input", "output", "cache_read", "cache_write",
                          "cost_usd", "cost_observed_calls", "tiers"])
        self.assertEqual(list(doc["days"][0]["quota"]["claude"]), ["5h", "7d", "month"])
        self.assertEqual(list(doc["days"][0]["quota"]["claude"]["7d"]),
                         ["sample_count", "max_used_pct", "observed_increase_pct",
                          "comparable_delta_count", "reset_peaks"])
        self.assertIsNone(json.loads(self.rollup("2026-11-04", "2026-11-05", "--json"))["period"]["label"])

    def test_coverage_lists_every_source_with_utc_freshness(self):
        t = utcnow().replace(microsecond=0) - timedelta(minutes=1)
        self.claude_file("a.jsonl", [self.claude_event("m1", iso(t))])
        self.sync("--claude-root", self.tmp / "claude")
        doc = json.loads(self.rollup("2026-11-01", "2026-11-01", "--json"))
        cov = doc["coverage"]
        self.assertEqual([c["source"] for c in cov],
                         ["claude", "codex", "opencode", "opencode-v2", "proxy-polls",
                          "codex-limits", "claude-statusline", "antigravity-usage"])
        self.assertEqual(list(cov[0]), ["source", "status", "last_attempt", "last_seen", "rejected",
                                        "capabilities"])
        self.assertEqual((cov[0]["status"], cov[0]["last_seen"]), ("ok", iso(t)))
        by_source = {c["source"]: c for c in cov}
        self.assertEqual(by_source["claude"]["capabilities"], ["usage"])
        self.assertNotIn("quota", by_source["claude"]["capabilities"])
        self.assertEqual(by_source["proxy-polls"]["capabilities"], ["quota"])
        self.assertNotIn("usage", by_source["proxy-polls"]["capabilities"])
        self.assertEqual({c["status"] for c in cov[1:]}, {"missing"})  # absent capabilities visible
        self.assertTrue(all(c["last_attempt"].endswith("Z") for c in cov if c["last_attempt"]))
        self.assertNotIn(str(self.tmp), json.dumps(doc))

    def test_london_dst_days_and_utc_midnight_neighbours(self):
        self.seed([dict(ts=ts, subscription="claude", input=i + 1) for i, ts in enumerate([
            "2026-03-28T23:30:00.000Z",  # 23:30 GMT Mar 28, before the 23h day
            "2026-03-29T00:00:00.000Z",  # local midnight Mar 29
            "2026-03-29T22:59:00.000Z",  # 23:59 BST Mar 29
            "2026-03-29T23:30:00.000Z"])])  # 00:30 BST Mar 30
        doc = json.loads(self.rollup("2026-03-29", "2026-03-30", "--json"))
        self.assertEqual([d["usage"]["claude"]["input"] for d in doc["days"]], [5, 4])
        self.assertEqual(doc["period"]["usage"]["claude"]["input"], 9)
        self.db.unlink()  # positive control for the 25h autumn day
        self.seed([dict(ts=ts, subscription="claude") for ts in [
            "2026-10-24T22:30:00.000Z",  # 23:30 BST Oct 24
            "2026-10-24T23:30:00.000Z",  # 00:30 BST Oct 25
            "2026-10-25T23:30:00.000Z",  # 23:30 GMT Oct 25
            "2026-10-26T00:30:00.000Z"]])  # 00:30 GMT Oct 26
        day = json.loads(self.rollup("2026-10-25", "2026-10-25", "--json"))["days"][0]
        self.assertEqual(day["usage"]["claude"]["calls"], 2)

    def test_outputs_are_redacted_and_rollup_is_read_only(self):
        path, session = "/home/private-project/repo", "session-SECRET-1"
        self.seed([dict(ts="2026-11-04T10:00:00.000Z", subscription="claude", input=7,
                        project=path, session=session, model=SECRET, agent=SECRET)])
        before = self.db.read_bytes()
        tsv = self.rollup("2026-11-04", "2026-11-04")
        doc = self.rollup("2026-11-04", "2026-11-04", "--json")
        self.assertEqual(json.loads(doc)["days"][0]["usage"]["claude"]["input"], 7)  # numeric control
        for text in (tsv, doc):
            self.assertNotIn(path, text)
            self.assertNotIn(session, text)
            self.assertNotIn(SECRET, text)
        self.assertIn(SECRET.encode(), before)  # positive control: the fixture really was stored
        state = (self.rows(), self.quota(), self.marks())
        self.rollup("2026-11-04", "2026-11-04")
        self.assertEqual((self.rows(), self.quota(), self.marks()), state)  # no derived writes

    def test_tsv_union_header_and_null_versus_zero(self):
        self.seed([dict(ts="2026-11-04T10:00:00.000Z", subscription="claude", input=2)])
        lines = self.rollup("2026-11-04", "2026-11-04").splitlines()
        self.assertEqual(lines[0].split("\t"), ROLLUP_HEADER)
        self.assertEqual(len(ROLLUP_HEADER), 20)
        rows = [dict(zip(ROLLUP_HEADER, line.split("\t"))) for line in lines[1:]]
        total = next(r for r in rows if r["row_type"] == "usage"
                     and r["subscription"] == "claude" and r["tier"] == "")
        self.assertEqual((total["calls"], total["input"], total["cost_usd"],
                          total["cost_observed_calls"]), ("1", "2", "unknown", "0"))
        self.assertEqual(total["capabilities"], "unknown")  # non-coverage rows stay NULL
        tier = next(r for r in rows if r["row_type"] == "usage"
                    and r["subscription"] == "claude" and r["tier"] == "unattributed")
        self.assertEqual(tier["input"], "2")
        empty = next(r for r in rows if r["row_type"] == "quota"
                     and r["subscription"] == "claude" and r["window"] == "5h")
        self.assertEqual((empty["sample_count"], empty["max_used_pct"]), ("0", "unknown"))
        coverage = next(r for r in rows if r["row_type"] == "coverage")
        self.assertEqual((coverage["source"], coverage["status"], coverage["capabilities"]),
                         ("claude", "missing", "usage"))
        self.assertTrue(any(r["date"] == "period" for r in rows))

    def test_help_and_report_check_surfaces_are_unchanged(self):
        help_text = self.run_cli("rollup", "--help")
        for flag in ("--from", "--to", "--config", "--json"):
            self.assertIn(flag, help_text)
        for forbidden in ("--md", "--seat", "--weekly", "--threshold"):
            self.assertNotIn(forbidden, help_text)
        self.assertIn("rollup", SCRIPT.read_text().split('"""')[1])
        report_help = self.run_cli("report", "--help")
        self.assertIn("--stage", report_help)
        self.assertNotIn("rollup", report_help)
        self.seed([dict(ts="2026-11-04T10:00:00.000Z", subscription="claude", tier="2", input=10)])
        self.assertEqual(self.run_cli("report").splitlines()[0],
                         "2026-11-04\tclaude\t2\t1\t10\t0\t0\t0")
        cfg = self.config(thresholds={"claude": {"unit": "tokens", "window_hours": 5, "limit": 100,
                                                 "downgrade_at": 0.7, "skip_tier3_at": 0.9}})
        self.assertEqual(self.run_cli("check", "--config", cfg, "--now", "2026-11-04T12:00:00Z"),
                         "claude\tok\t10/100 tokens in 5h\n")


class Route(Case):
    NOW = "2026-12-04T12:00:00Z"  # a Friday, outside peak hours
    PEAK = "2026-12-04T07:00:00Z"
    T = {"downgrade_at": 70, "skip_tier3_at": 90, "max_age_hours": 6}
    WINDOWS = {"5h": 48, "7d": 48, "month": 48}
    POOLS = {"opencode": {"model": "m", "members": ["opencode-go", "opencode-cc"]},
             "codex": {"members": ["openai"]}, "claude": {"members": ["claude"]}}
    PEAK_CFG = {"days": ["mon", "tue", "wed", "thu", "fri"], "utc": ["01:00-04:00", "06:00-10:00"]}

    UBR = dict(long_window={"claude": "7d", "openai": "7d", "antigravity": "7d", "antigravity-3p": "7d",
                            "opencode-go": "month", "opencode-cc": "month"},
               use_before_reset_hours={"7d": 48, "month": 168}, min_surplus=10)

    def cfg(self, pools=None, subs=None, extra=None):
        qt = {s: {w: {**self.T, "max_age_hours": h} for w, h in self.WINDOWS.items() if w != "month" or s.startswith("opencode")}
              for s in subs or ("opencode-go", "opencode-cc", "openai", "claude")}
        return self.config(quota_thresholds=qt, route_pools=pools or self.POOLS, peak_hours=self.PEAK_CFG,
                           **self.UBR, **(extra or {}))

    def put(self, sub, pct, window=None, ts="2026-12-04T00:00:00Z", resets=None):
        self.run_cli("report")
        c = sqlite3.connect(self.db)
        try:
            for w in [window] if window else [w for w in self.WINDOWS if w != "month" or sub.startswith("opencode")]:
                c.execute("insert into quota values ('s',?,?,?,?,?,null)", (sub, w, ts, pct, resets))
            c.commit()
        finally:
            c.close()

    def route(self, now=None, expect=0, task=None, **kw):
        args = ["--task", task] if task else []
        out = self.run_cli("route", "--config", self.cfg(**kw), "--now", now or self.NOW, "--json", *args,
                           expect=expect)
        d = json.loads(out)
        self.ranked = d["ranked"]
        return d["choice"], {p["pool"]: p for p in d["pools"]}

    def seed(self, sub, used, resets, long="7d", first=None, short=5, earlier=()):
        """Long-window samples at 14:00 yesterday (first, default `used`) and 11:00 today; short windows at 11:00."""
        for ts, pct, rs in (*earlier, ("2026-12-03T14:00:00Z", used if first is None else first, resets),
                            ("2026-12-04T11:00:00Z", used, resets)):
            self.put(sub, pct, window=long, ts=ts, resets=rs)
        for w in ("5h", "7d", "month"):
            if w != long and (w != "month" or sub.startswith("opencode")):
                self.put(sub, short if w == "5h" else 10, window=w, ts="2026-12-04T11:00:00Z")

    R20 = "2026-12-05T08:00:00Z"  # 20 h after NOW

    def test_pool_close_to_its_weekly_reset_with_surplus_wins_over_more_headroom(self):
        self.seed("claude", 60, self.R20)
        self.seed("openai", 10, "2026-12-09T08:00:00Z")
        choice, pools = self.route(pools={k: self.POOLS[k] for k in ("codex", "claude")})
        self.assertEqual(choice, "claude")
        self.assertEqual(self.ranked, ["claude", "codex"])
        self.assertEqual((pools["claude"]["expiring"], pools["claude"]["surplus"], pools["claude"]["hours_left"]),
                         (True, 40, 20))
        self.assertFalse(pools["codex"]["expiring"])

    def test_burn_that_uses_the_surplus_before_reset_gives_no_priority(self):
        self.seed("claude", 60, self.R20, first=20)  # 40 points in 21 h: surplus 40 - 38.1 < 10
        self.seed("openai", 10, "2026-12-09T08:00:00Z")
        choice, pools = self.route(pools={k: self.POOLS[k] for k in ("codex", "claude")})
        self.assertEqual(choice, "codex")
        self.assertFalse(pools["claude"]["expiring"])

    def test_samples_from_before_a_reset_are_not_used_for_burn(self):
        old = ("2026-12-03T14:00:00Z", 0, "2026-12-03T20:00:00Z")  # previous cycle, used 0
        for ts, pct in (("2026-12-04T06:00:00Z", 60), ("2026-12-04T11:00:00Z", 60)):
            self.put("claude", pct, window="7d", ts=ts, resets=self.R20)
        self.put("claude", 0, window="7d", ts=old[0], resets=old[2])
        self.put("claude", 5, window="5h", ts="2026-12-04T11:00:00Z")
        self.seed("openai", 10, "2026-12-09T08:00:00Z")
        choice, pools = self.route(pools={k: self.POOLS[k] for k in ("codex", "claude")})
        self.assertEqual((choice, pools["claude"]["surplus"]), ("claude", 40))

    def test_two_claude_samples_with_resets_9_minutes_apart_share_a_cycle(self):
        self.put("claude", 40, window="7d", ts="2026-12-03T14:00:00Z", resets="2026-12-05T08:00:00Z")
        self.put("claude", 60, window="7d", ts="2026-12-04T11:00:00Z", resets="2026-12-05T08:09:00Z")
        self.put("claude", 5, window="5h", ts="2026-12-04T11:00:00Z")
        choice, pools = self.route(pools={"claude": self.POOLS["claude"]})
        self.assertTrue(pools["claude"]["expiring"])
        self.assertAlmostEqual(pools["claude"]["surplus"], 40 - 20 / 21 * (20 + 9 / 60), places=3)

    def test_sparse_samples_give_unknown_burn_and_no_priority(self):
        self.put("claude", 60, window="7d", ts="2026-12-04T11:00:00Z", resets=self.R20)
        self.put("claude", 5, window="5h", ts="2026-12-04T11:00:00Z")
        self.put("claude", 60, window="7d", ts="2026-12-04T10:00:00Z", resets=self.R20)  # only 1 h apart
        _, pools = self.route(pools={"claude": self.POOLS["claude"]})
        self.assertEqual((pools["claude"]["expiring"], pools["claude"]["surplus"]), (False, None))

    def test_pool_outside_the_priority_window_gets_none(self):
        self.seed("claude", 60, "2026-12-06T20:00:00Z")  # 56 h
        self.seed("openai", 10, "2026-12-09T08:00:00Z")
        choice, pools = self.route(pools={k: self.POOLS[k] for k in ("codex", "claude")})
        self.assertEqual((choice, pools["claude"]["expiring"]), ("codex", False))

    def test_expiring_pool_with_a_skip_tier3_short_window_is_ineligible(self):
        self.seed("claude", 60, self.R20, short=95)
        self.seed("openai", 10, "2026-12-09T08:00:00Z")
        choice, pools = self.route(pools={k: self.POOLS[k] for k in ("codex", "claude")})
        self.assertEqual((choice, pools["claude"]["eligible"], pools["claude"]["expiring"]), ("codex", False, False))
        self.assertEqual(self.ranked, ["codex"])

    def test_short_windows_never_reduce_the_surplus(self):
        self.seed("claude", 40, self.R20, short=85)  # eligible (downgrade tier), little 5h room left
        _, pools = self.route(pools={"claude": self.POOLS["claude"]})
        # Q188 r2 A1: state 1 on any window is rest, never expiring; the surplus itself is unchanged
        self.assertEqual((pools["claude"]["expiring"], pools["claude"]["surplus"]), (False, 60))

    def test_fresh_sample_with_an_elapsed_reset_gives_no_priority(self):
        self.seed("claude", 60, "2026-12-04T09:00:00Z")
        _, pools = self.route(pools={"claude": self.POOLS["claude"]})
        self.assertEqual((pools["claude"]["expiring"], pools["claude"]["hours_left"]), (False, None))

    def test_opencode_needs_every_eligible_member_expiring(self):
        self.seed("opencode-cc", 50, "2026-12-08T20:00:00Z", long="month")  # 104 h, inside 168 h
        self.seed("opencode-go", 50, "2027-01-01T00:00:00Z", long="month")
        self.seed("openai", 5, "2026-12-09T08:00:00Z")
        pools = {k: self.POOLS[k] for k in ("opencode", "codex")}
        choice, rows = self.route(pools=pools)
        self.assertEqual((choice, rows["opencode"]["expiring"]), ("codex", False))
        c = sqlite3.connect(self.db)  # positive control: both members inside the window
        c.execute("delete from quota where subscription='opencode-go'")
        c.commit()
        c.close()
        self.seed("opencode-go", 50, "2026-12-08T20:00:00Z", long="month")
        choice, rows = self.route(pools=pools)
        self.assertEqual((choice, rows["opencode"]["expiring"]), ("opencode", True))

    def test_plan_task_can_choose_antigravity_and_question_never_does(self):
        pools = {**self.POOLS, "antigravity": {"members": ["antigravity"]}}
        subs = ("opencode-go", "opencode-cc", "openai", "claude", "antigravity")
        self.put("antigravity", 5)
        self.put("openai", 20)
        self.put("claude", 20)
        choice, rows = self.route(pools=pools, subs=subs, task="plan")
        self.assertEqual((choice, sorted(rows)), ("antigravity", ["antigravity", "claude", "codex"]))
        choice, rows = self.route(pools=pools, subs=subs)
        self.assertEqual((choice, "antigravity" in rows), ("codex", False))
        self.run_cli("route", "--config", self.cfg(pools=pools, subs=subs,
                                                  extra={"route_tasks": {"question": ["antigravity", "codex"]}}),
                     "--now", self.NOW, expect=3)

    def test_plan_ties_prefer_antigravity_then_codex_then_claude_and_ranked_skips_ineligible(self):
        pools = {**self.POOLS, "antigravity": {"members": ["antigravity"]}}
        subs = ("opencode-go", "opencode-cc", "openai", "claude", "antigravity")
        for sub in ("antigravity", "openai", "claude"):
            self.put(sub, 20)
        self.route(pools=pools, subs=subs, task="plan")
        self.assertEqual(self.ranked, ["antigravity", "codex", "claude"])
        self.put("openai", 95, ts="2026-12-04T01:00:00Z")  # newer, skip-tier3: codex ineligible
        _, rows = self.route(pools=pools, subs=subs, task="plan")
        self.assertEqual((rows["codex"]["eligible"], self.ranked), (False, ["antigravity", "claude"]))

    def test_q187_review_fixes(self):
        # sparse burn: one fresh long-window sample with a reset 20 h away keeps hours_left, not expiring
        self.put("claude", 30, window="5h")
        self.put("claude", 30, window="7d", ts="2026-12-04T11:30:00Z", resets="2026-12-05T08:00:00Z")
        _, rows = self.route()
        self.assertEqual((rows["claude"]["expiring"], rows["claude"]["surplus"], round(rows["claude"]["hours_left"])),
                         (False, None, 20))
        # falling use cannot raise surplus above headroom
        self.db.unlink()
        self.put("claude", 30, window="5h")
        self.put("claude", 80, window="7d", ts="2026-12-04T01:00:00Z", resets="2026-12-05T08:00:00Z")
        self.put("claude", 70, window="7d", ts="2026-12-04T11:00:00Z", resets="2026-12-05T08:00:00Z")
        _, rows = self.route()
        self.assertEqual(rows["claude"]["surplus"], 30)

    # ------------------------------------------------------------ Q188 pace term (fixed clock: NOW)

    AG = {**POOLS, "antigravity": {"members": ["antigravity"]}}
    AG_SUBS = ("opencode-go", "opencode-cc", "openai", "claude", "antigravity")

    @classmethod
    def at(cls, hours):
        """ISO time `hours` after the 11:00 sample of seed(): a reset `hours` away at the sample time."""
        return (datetime(2026, 12, 4, 11, tzinfo=timezone.utc) + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def cfg_file(self, edit, **kw):
        cfg = json.loads(Path(self.cfg(**kw)).read_text())
        edit(cfg)
        path = self.tmp / "edited.json"
        path.write_text(json.dumps(cfg))
        return path

    def test_fresh_reset_is_not_over_pace(self):
        self.seed("claude", 5, self.at(166))  # 2 h after the reset: 5 * 168 / max(2, 12) = 70
        _, rows = self.route(pools={"claude": self.POOLS["claude"]})
        self.assertEqual((rows["claude"]["projected"], rows["claude"]["over_pace"], rows["claude"]["pace_class"]),
                         (70, False, "steady"))
        self.db.unlink()  # Claude +1 h pad: hours_left 169 > 168 clamps elapsed at 0
        self.seed("claude", 5, self.at(169))
        _, rows = self.route(pools={"claude": self.POOLS["claude"]})
        self.assertEqual((rows["claude"]["projected"], rows["claude"]["pace_class"]), (70, "steady"))
        self.db.unlink()  # positive control: without the 12 h floor the same pool is over pace
        self.seed("claude", 5, self.at(166))
        _, rows = self.route(pools={"claude": self.POOLS["claude"]}, extra={"min_elapsed_hours": 1})
        self.assertEqual((rows["claude"]["projected"], rows["claude"]["over_pace"], rows["claude"]["pace_class"]),
                         (420, True, "rest"))

    def test_claude_26_pct_at_20_h_is_over_pace_and_ranks_after_a_steady_pool(self):
        pools = {k: self.POOLS[k] for k in ("codex", "claude")}
        self.seed("claude", 26, self.at(148))  # 26 * 168 / 20 = 218.4 > skip_tier3_at 90
        self.seed("openai", 50, self.at(60))  # 50 * 168 / 108 = 77.8: steady, less headroom
        choice, rows = self.route(pools=pools)
        self.assertAlmostEqual(rows["claude"]["projected"], 218.4)
        self.assertEqual((rows["claude"]["over_pace"], rows["claude"]["pace_class"]), (True, "rest"))
        self.assertEqual((choice, self.ranked, rows["codex"]["pace_class"]), ("codex", ["codex", "claude"], "steady"))
        self.db.unlink()  # positive control: the same use 108 h into the week is on pace and wins on headroom
        self.seed("claude", 26, self.at(60))
        self.seed("openai", 50, self.at(60))
        choice, rows = self.route(pools=pools)
        self.assertEqual((choice, rows["claude"]["over_pace"], rows["claude"]["pace_class"]), ("claude", False, "steady"))

    def test_05_12_facts_route_implement_to_antigravity(self):
        self.seed("claude", 26, self.at(148), short=77)
        self.seed("antigravity", 5.7, self.at(142))
        self.seed("opencode-go", 98, self.at(406), long="month")  # skip-tier3: ineligible member
        self.seed("opencode-cc", 54.5, self.at(406), long="month")  # 54.5 * 720 / 314 = 125: over pace
        choice, rows = self.route(pools=self.AG, subs=self.AG_SUBS, task="implement")
        self.assertEqual((choice, sorted(rows)), ("antigravity", ["antigravity", "claude", "opencode"]))
        self.assertEqual(self.ranked, ["antigravity", "opencode", "claude"])
        self.assertEqual([rows[p]["pace_class"] for p in ("antigravity", "claude", "opencode")],
                         ["steady", "rest", "rest"])
        self.assertTrue(rows["claude"]["over_pace"] and rows["opencode"]["over_pace"])

    def test_measured_burn_overrides_pace_toward_caution(self):
        # pace alone allows expiry (60 * 168 / 148 = 68); the measured burn spends the surplus before reset
        self.seed("claude", 60, self.R20, first=20)
        _, rows = self.route(pools={"claude": self.POOLS["claude"]})
        self.assertEqual((rows["claude"]["over_pace"], rows["claude"]["expiring"], rows["claude"]["pace_class"]),
                         (False, False, "steady"))
        self.db.unlink()  # positive control: flat burn, same pace, is expiring
        self.seed("claude", 60, self.R20)
        _, rows = self.route(pools={"claude": self.POOLS["claude"]})
        self.assertEqual((rows["claude"]["expiring"], rows["claude"]["pace_class"]), (True, "expiring"))

    def test_80_pct_at_130_h_with_38_h_left_and_flat_burn_is_not_expiring(self):
        self.seed("claude", 80, self.at(38))  # Q187 alone: surplus 20 in 38 h; pace 80 * 168 / 130 = 103.4
        _, rows = self.route(pools={"claude": self.POOLS["claude"]})
        self.assertEqual((rows["claude"]["surplus"], rows["claude"]["over_pace"]), (20, True))
        self.assertEqual((rows["claude"]["expiring"], rows["claude"]["pace_class"]), (False, "rest"))
        self.db.unlink()  # positive control: 60 % at 38 h left is on pace (77.5) and expiring
        self.seed("claude", 60, self.at(38))
        _, rows = self.route(pools={"claude": self.POOLS["claude"]})
        self.assertEqual((rows["claude"]["expiring"], rows["claude"]["pace_class"]), (True, "expiring"))

    def test_weekly_projection_of_95_above_skip_tier3_at_90_is_not_expiring(self):
        self.seed("claude", 95 * 122 / 168, self.at(46))  # projected 95: <= 100 but over pace; 7d state 0
        _, rows = self.route(pools={"claude": self.POOLS["claude"]})
        self.assertAlmostEqual(rows["claude"]["projected"], 95)
        self.assertEqual((rows["claude"]["over_pace"], rows["claude"]["expiring"], rows["claude"]["pace_class"]),
                         (True, False, "rest"))
        self.db.unlink()  # positive control: projected 89 is expiring
        self.seed("claude", 89 * 122 / 168, self.at(46))
        _, rows = self.route(pools={"claude": self.POOLS["claude"]})
        self.assertEqual((rows["claude"]["over_pace"], rows["claude"]["pace_class"]), (False, "expiring"))

    def test_missing_resets_at_gives_pace_unknown_and_rest_without_a_crash(self):
        pools = {k: self.POOLS[k] for k in ("codex", "claude")}
        self.put("claude", 10)  # no resets_at: headroom 90
        self.seed("openai", 50, self.at(60))  # steady, headroom 50
        choice, rows = self.route(pools=pools)
        self.assertEqual((rows["claude"]["projected"], rows["claude"]["over_pace"], rows["claude"]["pace_class"]),
                         (None, None, "rest"))
        self.assertEqual((choice, self.ranked), ("codex", ["codex", "claude"]))
        out = self.run_cli("route", "--config", self.cfg(pools=pools), "--now", self.NOW)
        self.assertEqual([line.split("\t")[7] for line in out.splitlines()[:2]], ["steady:77.8", "rest:unknown"])

    def test_fresh_sample_with_an_elapsed_reset_gives_pace_unknown(self):
        self.seed("claude", 60, "2026-12-04T09:00:00Z")
        _, rows = self.route(pools={"claude": self.POOLS["claude"]})
        self.assertEqual((rows["claude"]["projected"], rows["claude"]["pace_class"]), (None, "rest"))

    def test_mixed_members_take_the_worst_member(self):
        pools = {"opencode": self.POOLS["opencode"]}
        self.seed("opencode-cc", 20, self.at(360), long="month")  # 20 * 720 / 360 = 40
        self.seed("opencode-go", 50, self.at(360), long="month")  # 100: over pace
        _, rows = self.route(pools=pools)
        self.assertEqual((rows["opencode"]["projected"], rows["opencode"]["over_pace"], rows["opencode"]["pace_class"]),
                         (100, True, "rest"))
        self.db.unlink()  # one member without resets_at: the pool pace is unknown
        self.seed("opencode-cc", 20, self.at(360), long="month")
        self.put("opencode-go", 20)
        _, rows = self.route(pools=pools)
        self.assertEqual((rows["opencode"]["projected"], rows["opencode"]["pace_class"]), (None, "rest"))
        self.db.unlink()  # positive control: both members on pace
        self.seed("opencode-cc", 20, self.at(360), long="month")
        self.seed("opencode-go", 30, self.at(360), long="month")
        _, rows = self.route(pools=pools)
        self.assertEqual((rows["opencode"]["projected"], rows["opencode"]["pace_class"]), (60, "steady"))

    def test_downgrade_state_on_a_short_window_ranks_after_pools_at_state_0(self):
        def thresholds(cfg):
            cfg["quota_thresholds"]["openai"]["5h"].update(downgrade_at=85, skip_tier3_at=95)
        pools = {k: self.POOLS[k] for k in ("codex", "claude")}
        self.seed("claude", 10, self.at(60), short=75)  # 5h downgrade-model, headroom 25
        self.seed("openai", 10, self.at(60), short=80)  # 5h state 0 under 85, headroom 20
        out = json.loads(self.run_cli("route", "--config", self.cfg_file(thresholds, pools=pools), "--now", self.NOW,
                                      "--json"))
        self.assertEqual((out["choice"], out["ranked"]), ("codex", ["codex", "claude"]))
        self.assertEqual([p["pace_class"] for p in out["pools"]], ["steady", "rest"])
        self.db.unlink()  # positive control: claude at state 0 wins on headroom
        self.seed("claude", 10, self.at(60), short=65)
        self.seed("openai", 10, self.at(60), short=80)
        out = json.loads(self.run_cli("route", "--config", self.cfg_file(thresholds, pools=pools), "--now", self.NOW,
                                      "--json"))
        self.assertEqual(out["ranked"], ["claude", "codex"])

    def test_implement_task_pools_and_tie_order(self):
        for sub in ("antigravity", "openai", "claude", "opencode-go", "opencode-cc"):
            self.put(sub, 20)
        choice, rows = self.route(pools=self.AG, subs=self.AG_SUBS, task="implement")
        self.assertEqual((choice, self.ranked), ("antigravity", ["antigravity", "claude", "opencode"]))
        self.assertNotIn("codex", rows)
        for order in (["codex", "claude"], ["antigravity", "nope"]):  # codex is not an implementer
            self.run_cli("route", "--config", self.cfg(pools=self.AG, subs=self.AG_SUBS,
                                                      extra={"route_tasks": {"implement": order}}),
                         "--now", self.NOW, "--task", "implement", expect=3)
        self.route(pools=self.AG, subs=self.AG_SUBS, task="implement",  # positive control: a legal override loads
                   extra={"route_tasks": {"implement": ["claude", "antigravity"]}})
        self.assertEqual(self.ranked, ["claude", "antigravity"])

    def test_expiring_needs_every_window_at_state_0(self):
        pools = {k: self.POOLS[k] for k in ("codex", "claude")}
        self.seed("claude", 40, self.R20, short=85)  # on pace (45.7), Q187 surplus 60, 5h downgrade-model
        self.seed("openai", 10, self.at(60))  # steady
        choice, rows = self.route(pools=pools)
        self.assertEqual((rows["claude"]["over_pace"], rows["claude"]["expiring"], rows["claude"]["pace_class"]),
                         (False, False, "rest"))
        self.assertEqual((choice, self.ranked), ("codex", ["codex", "claude"]))
        self.db.unlink()  # positive control: the same pool with its 5h window at state 0 stays expiring
        self.seed("claude", 40, self.R20, short=5)
        self.seed("openai", 10, self.at(60))
        choice, rows = self.route(pools=pools)
        self.assertEqual((choice, rows["claude"]["pace_class"]), ("claude", "expiring"))

    def test_projection_does_not_change_without_a_new_sample(self):
        pools = {"claude": self.POOLS["claude"]}
        later = "2026-12-04T17:00:00Z"  # five hours after NOW, no new sample
        self.seed("claude", 26, self.at(123))  # 45 h into the week at the sample: 26 * 168 / 45 = 97.1
        rows = [self.route(now=now, pools=pools)[1]["claude"] for now in (self.NOW, later)]
        self.assertAlmostEqual(rows[0]["projected"], 26 * 168 / 45)
        self.assertEqual([(r["projected"], r["over_pace"], r["pace_class"]) for r in rows],
                         [(rows[0]["projected"], True, "rest")] * 2)
        self.put("claude", 30, window="7d", ts="2026-12-04T16:00:00Z", resets=self.at(123))  # control: new sample
        _, new = self.route(now=later, pools=pools)
        self.assertAlmostEqual(new["claude"]["projected"], 30 * 168 / 50)

    def test_min_elapsed_hours_must_be_a_positive_finite_number(self):
        self.put("claude", 10)
        for value in (0, -1, "12", True, None, 1e400):
            bad = self.cfg_file(lambda c: c.update(min_elapsed_hours=value), pools={"claude": self.POOLS["claude"]})
            self.run_cli("route", "--config", bad, "--now", self.NOW, expect=3)
        ok = self.cfg_file(lambda c: c.update(min_elapsed_hours=6), pools={"claude": self.POOLS["claude"]})
        self.assertIn("choice claude", self.run_cli("route", "--config", ok, "--now", self.NOW))

    def test_route_tasks_must_be_an_object(self):
        cfg = json.loads(Path(self.cfg()).read_text())
        for value in ("plan", "", [], False, 0, None):
            cfg["route_tasks"] = value
            bad = self.tmp / "bad-tasks.json"
            bad.write_text(json.dumps(cfg))
            self.run_cli("route", "--config", bad, "--now", self.NOW, expect=3)

    def test_day_and_hour_countdowns_of_one_reset_share_a_cycle(self):
        spec = importlib.util.spec_from_file_location("usage_ledger_under_test", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        t = datetime(2026, 12, 4, 0, 0, tzinfo=timezone.utc)
        a = mod.parse_ts(mod.statusline_reset(t, "1d"))  # shown at T-24h30m
        b = mod.parse_ts(mod.statusline_reset(t + timedelta(hours=4, minutes=30), "20h"))  # shown at T-20h
        self.assertLessEqual(abs(a - b), timedelta(hours=2))

    def test_route_never_creates_or_migrates_the_ledger(self):
        self.db.unlink(missing_ok=True)
        self.assertEqual(self.route(expect=2)[0], None)  # missing ledger: no data, choice none
        self.assertFalse(self.db.exists())
        c = sqlite3.connect(self.db)  # a v1 ledger: usage table without the later columns, no quota table
        c.execute("create table usage (source text, key text, ts text, stage text)")
        c.execute("insert into usage values ('opencode','k','2026-12-04T00:00:00Z','gentle-ai-worker')")
        c.commit()
        c.close()
        before = self.db.read_bytes()
        self.assertEqual(self.route(expect=2)[0], None)
        self.assertEqual(self.db.read_bytes(), before)
        self.db.unlink()
        self.put("claude", 10)  # positive control: a current ledger still routes
        self.assertEqual(self.route()[0], "claude")

    def test_route_reads_the_kernel_resolved_ledger_and_refuses_a_future_schema(self):
        self.put("claude", 10)
        (self.tmp / "state" / "run").mkdir(parents=True)
        self.db.rename(self.tmp / "state" / "ledger.sqlite")
        (self.tmp / "work").mkdir()
        (self.tmp / "work" / "current").symlink_to(self.tmp / "state" / "run")
        decoy = sqlite3.connect(self.tmp / "work" / "ledger.sqlite")  # what a lexical fold of ".." would open
        decoy.execute("create table quota (source,subscription,window,ts,used_pct,resets_at,cap_usd)")
        decoy.commit()
        decoy.close()
        env = {"USAGE_LEDGER_DB": f"{self.tmp}/work/current/../ledger.sqlite"}
        with mock.patch.dict(os.environ, env):
            p = subprocess.run([sys.executable, str(SCRIPT), "route", "--config", str(self.cfg()), "--now", self.NOW],
                               capture_output=True, text=True, env={**os.environ})
        self.assertIn("choice claude", p.stdout, p.stderr)
        c = sqlite3.connect(self.tmp / "state" / "ledger.sqlite")
        c.execute("PRAGMA user_version=999")
        c.commit()
        c.close()
        with mock.patch.dict(os.environ, env):
            p = subprocess.run([sys.executable, str(SCRIPT), "route", "--config", str(self.cfg()), "--now", self.NOW],
                               capture_output=True, text=True, env={**os.environ})
        self.assertEqual(p.returncode, 3, p.stderr)

    def test_unknown_pool_or_task_is_a_bad_config(self):
        self.run_cli("route", "--config", self.cfg(pools={"other": {"members": ["claude"]}}), "--now", self.NOW, expect=3)
        self.run_cli("route", "--config", self.cfg(), "--now", self.NOW, "--task", "nope", expect=3)

    def test_cc_only_member_headroom_when_go_is_skip(self):
        self.put("opencode-go", 97)
        self.put("opencode-cc", 54)
        choice, pools = self.route()
        self.assertTrue(pools["opencode"]["eligible"])
        self.assertEqual(pools["opencode"]["headroom"], 46)

    SPLIT = {"opencode-go": {"members": ["opencode-go"]}, "opencode-cc": {"members": ["opencode-cc"]},
             "codex": {"members": ["openai"]}}
    SPLIT_TASKS = {"route_tasks": {"question": ["opencode-go", "opencode-cc", "codex"]}}

    def test_separate_go_and_cc_pools_rank_one_by_one(self):
        self.put("opencode-go", 97)
        self.put("opencode-cc", 54)
        self.put("openai", 60)
        choice, pools = self.route(pools=self.SPLIT, extra=self.SPLIT_TASKS)
        self.assertEqual((choice, self.ranked), ("opencode-cc", ["opencode-cc", "codex"]))
        self.assertEqual((pools["opencode-go"]["eligible"], pools["opencode-cc"]["headroom"]), (False, 46))

    def test_peak_hours_stop_the_separate_pools_too(self):
        for sub in ("opencode-go", "opencode-cc", "openai"):
            self.put(sub, 10)
        choice, pools = self.route(now=self.PEAK, pools=self.SPLIT, extra=self.SPLIT_TASKS)
        self.assertEqual((choice, pools["opencode-go"]["reason"], pools["opencode-cc"]["reason"]),
                         ("codex", "peak hours", "peak hours"))

    def test_go_only_member_list_is_not_eligible_at_go_97(self):
        self.put("opencode-go", 97)
        self.put("opencode-cc", 54)
        self.put("openai", 50)
        _, pools = self.route(pools={**self.POOLS, "opencode": {"model": "m", "members": ["opencode-go"]}})
        self.assertFalse(pools["opencode"]["eligible"])

    def test_pool_headroom_is_the_smallest_member_headroom_so_codex_wins(self):
        self.put("opencode-go", 60)
        self.put("opencode-cc", 79)
        self.put("openai", 71)
        choice, pools = self.route()
        self.assertEqual(pools["opencode"]["headroom"], 21)
        self.assertEqual((choice, pools["codex"]["headroom"]), ("codex", 29))

    def test_old_sample_with_past_reset_is_unknown(self):
        self.put("openai", 99, ts="2026-12-01T11:00:00Z", resets="2026-12-01T12:00:00Z")
        choice, pools = self.route(pools={"codex": self.POOLS["codex"]}, expect=2)
        self.assertIsNone(choice)
        self.assertFalse(pools["codex"]["eligible"])

    def test_fresh_sample_past_reset_counts_as_zero(self):
        self.put("openai", 99, ts="2026-12-04T11:00:00Z", resets="2026-12-04T11:30:00Z")
        choice, pools = self.route(pools={"codex": self.POOLS["codex"]})
        self.assertEqual((choice, pools["codex"]["headroom"]), ("codex", 100))

    def test_future_reset_uses_the_sample(self):
        self.put("openai", 80, resets="2026-12-04T15:00:00Z")
        _, pools = self.route(pools={"codex": self.POOLS["codex"]})
        self.assertEqual(pools["codex"]["headroom"], 20)

    def test_missing_weekly_window_makes_subscription_unknown(self):
        self.put("openai", 10, window="5h")
        choice, pools = self.route(pools={"codex": self.POOLS["codex"]}, expect=2)
        self.assertIsNone(choice)
        self.assertFalse(pools["codex"]["eligible"])

    def test_larger_headroom_wins(self):
        self.put("opencode-go", 79)
        self.put("opencode-cc", 79)
        self.put("openai", 71)
        self.assertEqual(self.route()[0], "codex")

    def test_peak_hours_remove_opencode_but_not_others(self):
        self.put("opencode-go", 1)
        self.put("opencode-cc", 1)
        self.put("openai", 50)
        for now in (self.PEAK, "2026-12-04T01:00:00Z"):
            choice, pools = self.route(now=now)
            self.assertEqual((choice, pools["opencode"]["eligible"]), ("codex", False))
        self.assertEqual(self.route(now="2026-12-04T04:00:00Z")[0], "opencode")  # range end is exclusive
        self.assertEqual(self.route(now="2026-12-05T07:00:00Z")[0], "opencode")  # Saturday

    def test_ties_go_to_opencode_then_codex(self):
        for s in ("opencode-go", "opencode-cc", "openai", "claude"):
            self.put(s, 50)
        self.assertEqual(self.route()[0], "opencode")
        self.assertEqual(self.route(now=self.PEAK)[0], "codex")

    def test_downgrade_state_is_still_eligible(self):
        self.put("openai", 75)
        choice, pools = self.route(pools={"codex": self.POOLS["codex"]})
        self.assertEqual((choice, pools["codex"]["eligible"]), ("codex", True))

    def test_no_eligible_pool_prints_choice_none_and_exits_2(self):
        self.put("openai", 95)
        out = self.run_cli("route", "--config", self.cfg(pools={"codex": self.POOLS["codex"]}),
                           "--now", self.NOW, expect=2)
        self.assertTrue(out.rstrip().endswith("choice none"))

    def test_text_output_lines(self):
        self.put("openai", 50)
        out = self.run_cli("route", "--config", self.cfg(pools={"codex": self.POOLS["codex"]}), "--now", self.NOW)
        lines = out.splitlines()
        self.assertEqual(lines[0].split("\t"), ["codex", "yes", "50", "ok", "no", "-", "-", "rest:unknown"])
        self.assertEqual(lines[-1], "choice codex")

    # ---- Q189 U1: antigravity-claude pool and the advise task -------------------------------------------

    A3 = "1970-01-02T00:00:00Z"  # an unused Claude-and-GPT bucket reports this reset
    AC = {**POOLS, "antigravity": {"members": ["antigravity"]}, "antigravity-claude": {"members": ["antigravity-3p"]}}
    AC_SUBS = ("opencode-go", "opencode-cc", "openai", "claude", "antigravity", "antigravity-3p")

    def advise(self, task="advise", **kw):
        return self.route(pools=self.AC, subs=self.AC_SUBS, task=task, **kw)

    def test_advise_picks_antigravity_claude_when_unused_and_claude_is_steady(self):
        self.seed("claude", 20, "2026-12-09T08:00:00Z")
        self.put("antigravity-3p", 0, resets=self.A3)
        choice, rows = self.advise()
        self.assertEqual((choice, self.ranked), ("antigravity-claude", ["antigravity-claude", "claude"]))
        r = rows["antigravity-claude"]
        self.assertEqual((r["pace_class"], r["projected"], r["over_pace"], r["expiring"]), ("steady", 0, False, False))
        self.assertEqual(rows["claude"]["pace_class"], "steady")
        self.assertEqual(sorted(rows), ["antigravity-claude", "claude"])

    def test_unused_bucket_with_no_reset_is_also_steady(self):
        self.seed("claude", 20, "2026-12-09T08:00:00Z")
        self.put("antigravity-3p", 0)
        _, rows = self.advise()
        self.assertEqual(rows["antigravity-claude"]["pace_class"], "steady")

    def test_used_bucket_with_old_reset_is_not_treated_as_unused(self):
        self.put("antigravity-3p", 30, resets=self.A3)  # positive control: used > 0 keeps pace unknown
        _, rows = self.route(pools=self.AC, subs=self.AC_SUBS, task="advise")
        self.assertEqual(rows["antigravity-claude"]["pace_class"], "rest")

    def test_advise_falls_back_to_claude_when_antigravity_claude_is_skip_or_stale(self):
        self.seed("claude", 20, "2026-12-09T08:00:00Z")
        self.put("antigravity-3p", 0, resets=self.A3)
        self.assertEqual(self.advise()[0], "antigravity-claude")  # positive control
        self.put("antigravity-3p", 95, ts="2026-12-04T05:00:00Z", resets="2026-12-09T08:00:00Z")
        choice, rows = self.advise()
        self.assertEqual((choice, rows["antigravity-claude"]["eligible"], self.ranked), ("claude", False, ["claude"]))
        self.put("antigravity-3p", 0, ts="2026-12-01T00:00:00Z", resets=self.A3)  # stale: older than 48 h
        db = sqlite3.connect(self.db)
        db.execute("delete from quota where subscription='antigravity-3p' and ts > '2026-12-02'")
        db.commit()
        db.close()
        choice, rows = self.advise()
        self.assertEqual((choice, rows["antigravity-claude"]["eligible"]), ("claude", False))

    def test_advise_with_both_ineligible_exits_2_with_choice_none(self):
        self.put("claude", 95)
        self.put("antigravity-3p", 90)
        choice, _ = self.advise(expect=2)
        self.assertEqual((choice, self.ranked), (None, []))

    def test_plan_ranks_antigravity_before_antigravity_claude_at_equal_pace(self):
        self.seed("claude", 20, "2026-12-09T08:00:00Z")
        for sub in ("antigravity", "antigravity-3p"):
            self.put(sub, 0, resets=self.A3)
        self.put("openai", 95)
        choice, _ = self.advise(task="plan")
        self.assertEqual((choice, self.ranked), ("antigravity", ["antigravity", "antigravity-claude", "claude"]))

    def test_antigravity_claude_is_legal_only_in_plan_and_advise(self):
        for sub in ("claude", "antigravity-3p"):
            self.put(sub, 20)
        for task in ("advise", "plan"):  # positive controls
            self.advise(task=task, extra={"route_tasks": {task: ["antigravity-claude", "claude"]}})
        for task in ("question", "implement"):
            self.run_cli("route", "--config", self.cfg(pools=self.AC, subs=self.AC_SUBS,
                                                      extra={"route_tasks": {task: ["antigravity-claude", "claude"]}}),
                         "--now", self.NOW, "--task", task, expect=3)

    def test_plan_ranks_eligible_gemini_or_codex_before_steady_sonnet(self):
        self.put("antigravity-3p", 0, resets=self.A3)  # unused: steady
        self.put("antigravity", 60)  # pace unknown: rest, would rank after a steady pool
        self.put("openai", 95)
        self.put("claude", 95)
        choice, rows = self.advise(task="plan")
        self.assertEqual(rows["antigravity"]["pace_class"], "rest")
        self.assertEqual((choice, self.ranked), ("antigravity", ["antigravity", "antigravity-claude"]))
        self.put("antigravity", 95, ts="2026-12-04T05:30:00Z")  # positive control: no independent drafter left, Sonnet is chosen
        self.assertEqual(self.advise(task="plan")[0], "antigravity-claude")

    def test_antigravity_and_codex_are_refused_in_advise(self):
        for sub in ("claude", "antigravity", "openai"):
            self.put(sub, 20)
        self.advise(task="plan", extra={"route_tasks": {"plan": ["antigravity", "claude"]}})  # positive control
        self.run_cli("route", "--config", self.cfg(pools=self.AC, subs=self.AC_SUBS,
                                                  extra={"route_tasks": {"advise": ["antigravity", "claude"]}}),
                     "--now", self.NOW, "--task", "advise", expect=3)
        self.run_cli("route", "--config", self.cfg(pools=self.AC, subs=self.AC_SUBS,
                                                  extra={"route_tasks": {"advise": ["codex", "claude"]}}),
                     "--now", self.NOW, "--task", "advise", expect=3)
        self.advise(extra={"route_tasks": {"advise": ["claude"]}})  # positive control
        self.assertEqual(self.ranked, ["claude"])

    def test_real_config_has_the_advise_route_and_plan_order(self):
        real = SCRIPT.parent / "usage-ledger.thresholds.json"
        full = json.loads(real.read_text())
        self.assertEqual(full["route_pools"]["antigravity-claude"], {"members": ["antigravity-3p"]})
        self.assertEqual(full["route_tasks"]["advise"], ["antigravity-claude", "claude"])
        self.assertEqual(full["route_tasks"]["plan"], ["antigravity", "codex", "antigravity-claude", "claude"])
        self.assertEqual(full["long_window"]["antigravity-3p"], "7d")
        for w in ("5h", "7d"):
            t = full["quota_thresholds"]["antigravity-3p"][w]
            self.assertEqual((t["downgrade_at"], t["skip_tier3_at"]), (70, 85))
        p = self.run_proc("route", "--task", "advise", "--json", "--config", real, "--now", self.NOW)
        self.assertIn(p.returncode, (0, 2), p.stderr)
        self.assertIn("pools", json.loads(p.stdout))

    def test_real_config_loads_and_matches_live_v2_and_proxy(self):
        real = SCRIPT.parent / "usage-ledger.thresholds.json"
        pools = json.loads(real.read_text())["route_pools"]
        self.assertNotIn("opencode", pools)  # owner 27/12/26: Go and Command Code are separate
        self.assertEqual([pools[p]["members"] for p in ("opencode-go", "opencode-cc")], [["opencode-go"], ["opencode-cc"]])
        self.assertEqual(pools["opencode-go"]["model"], pools["opencode-cc"]["model"])
        pool = {"model": pools["opencode-go"]["model"], "members": ["opencode-go", "opencode-cc"]}
        p = self.run_proc("route", "--config", real, "--now", self.NOW)
        self.assertIn(p.returncode, (0, 2), p.stderr)
        for task in ("plan", "implement"):
            p = self.run_proc("route", "--task", task, "--config", real, "--now", self.NOW)
            self.assertIn(p.returncode, (0, 2), p.stderr)
        full = json.loads(real.read_text())
        self.assertEqual((full["route_tasks"]["implement"], full["min_elapsed_hours"]),
                         (["antigravity", "claude", "opencode-go", "opencode-cc"], 12))
        v2 = Path.home() / ".local/share/opencode-v2/config/opencode/opencode.json"
        reg = Path.home() / "opencode-go-proxy-worktrees/live/src/registry.jsonc"
        if not (v2.is_file() and reg.is_file()):
            self.skipTest("live V2 config or proxy registry absent")
        agents = json.loads(v2.read_text())["agent"]
        models = {agents[a]["model"].split("/", 1)[1] for a in ("gentle-orchestrator", "explore")}
        self.assertEqual(models, {pool["model"]})
        text = re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*', lambda m: m.group(1) or "", reg.read_text())
        backends = json.loads(re.sub(r",(\s*[}\]])", r"\1", text))["models"][pool["model"]]["backends"]
        names = {"go": "opencode-go", "cc": "opencode-cc"}
        self.assertEqual({names[b] for b in backends}, set(pool["members"]))


class Work(Case):
    DAY = "2026-12-04T"
    RESET = "2026-12-09T00:00:00.000Z"

    def setUp(self):
        super().setUp()
        self.a, self.b = ((self.tmp / n).resolve() for n in ("a", "b"))
        self.a.mkdir(), self.b.mkdir()
        self.run_cli("report")  # creates the ledger
        self.quota("claude", 10, "00:00")  # what came before the first sample is not known

    def quota(self, sub, pct, at, window="7d", source="s", resets=RESET):
        with contextlib.closing(sqlite3.connect(self.db)) as c:
            c.execute("insert into quota values (?,?,?,?,?,?,null)",
                      (source, sub, window, f"{self.DAY}{at}:00.000Z", pct, resets))
            c.commit()

    def use(self, folder, at, sub="claude", tokens=100, cost=None, **kw):
        with contextlib.closing(sqlite3.connect(self.db)) as c:
            c.execute("insert into usage (source,key,ts,subscription,project,input,output,cache_read,cost_usd)"
                      " values ('t',hex(randomblob(8)),?,?,?,?,?,?,?)",
                      (f"{self.DAY}{at}:00.000Z", sub, str(folder), tokens, kw.get("output", 0),
                       kw.get("cache_read", 0), cost))
            c.commit()

    def start(self, name, *folders, at="01:00", size="small", project="p", expect=0):
        args = [x for f in folders for x in ("--folder", f)]
        return self.run_cli("work", "start", "--name", name, "--project", project, "--size", size,
                            "--at", f"{self.DAY}{at}:00Z", *args, expect=expect)

    def end(self, name, at="20:00", expect=0, **kw):
        return self.run_cli("work", "end", "--name", name, "--at", f"{self.DAY}{at}:00Z",
                            *(x for k, v in kw.items() for x in (f"--{k}", v)), expect=expect)

    def doc(self, *args):
        return json.loads(self.run_cli("work", "list", "--json", *args))

    def used(self, name, sub="claude", window="7d"):
        entry = next(w for w in self.doc()["work"] if w["name"] == name)["usage"].get(sub)
        return entry and entry["windows"].get(window)

    def test_increase_is_divided_by_tokens_between_folders(self):
        self.start("one", self.a)
        self.start("two", self.b)
        self.use(self.a, "02:00", tokens=300)
        self.use(self.b / "sub", "02:10", tokens=100)
        self.quota("claude", 18, "03:00")
        self.assertEqual((self.used("one"), self.used("two")), (6, 2))

    def test_use_outside_the_time_or_folder_of_the_work_is_not_counted(self):
        self.start("one", self.a, at="02:00")
        self.end("one", at="03:00")
        for folder, at in ((self.a, "01:30"), (self.a, "02:30"), (self.a, "03:00"), (f"{self.a}-other", "02:30")):
            self.use(folder, at)
        self.quota("claude", 18, "04:00")
        self.assertEqual(self.used("one"), 2)

    def test_most_exact_folder_owns_the_use(self):
        self.start("outer", self.tmp.resolve())
        self.start("inner", self.a)
        self.use(self.a, "02:00")
        self.quota("claude", 12, "03:00")
        self.assertEqual((self.used("outer"), self.used("inner")), (None, 2))

    def test_same_folder_at_the_same_time_is_divided_equally_and_marked(self):
        self.start("one", self.a)
        self.start("two", self.a)
        self.use(self.a, "02:00")
        self.quota("claude", 14, "03:00")
        self.assertEqual((self.used("one"), self.used("two")), (2, 2))
        self.assertIn("(shared folder)", self.run_cli("work", "list"))

    def test_late_lower_samples_do_not_count_twice(self):
        self.start("one", self.a)
        self.use(self.a, "02:00")
        for pct, at in ((14, "03:00"), (11, "03:10"), (14, "03:20"), (12, "03:30")):
            self.quota("claude", pct, at)
        self.assertEqual(self.used("one"), 4)

    def test_a_new_quota_period_starts_from_zero(self):
        self.start("one", self.a)
        self.use(self.a, "02:00")
        self.quota("claude", 14, "03:00")
        self.use(self.a, "04:30")
        self.quota("claude", 3, "05:00", resets="2026-12-11T04:00:00.000Z")
        self.assertEqual(self.used("one"), 4 + 3)

    def test_first_use_of_a_31_day_month_counts(self):
        self.quota("opencode-go", 40, "00:10", window="month", resets="2026-12-04T01:30:00.000Z")
        self.start("one", self.a)
        self.use(self.a, "02:00", sub="opencode-go")
        self.quota("opencode-go", 2, "02:30", window="month", resets="2027-01-04T01:30:00.000Z")
        self.assertEqual(self.used("one", "opencode-go", "month"), 2)

    def test_resets_that_differ_by_seconds_are_one_period(self):
        self.start("one", self.a)
        self.quota("openai", 50, "00:30")
        self.use(self.a, "02:00", sub="openai")
        self.quota("openai", 51, "03:00", resets="2026-12-09T00:00:02.000Z")
        self.assertEqual(self.used("one", "openai"), 1)

    def test_zero_cost_rows_are_divided_by_tokens(self):
        self.start("one", self.a)
        self.use(self.a, "02:00", cost=0.0)
        self.quota("claude", 13, "03:00")
        self.assertEqual(self.used("one"), 3)

    def test_antigravity_increase_sampled_after_the_end_or_from_unused_counts(self):
        self.quota("antigravity", 0, "01:50", resets=None)
        self.start("one", self.a, at="02:01")
        self.end("one", at="02:08")
        self.start("later", self.b, at="02:30")
        self.quota("antigravity", 4, "02:10")
        self.assertEqual((self.used("one", "antigravity"), self.used("later", "antigravity")), (4, None))

    def test_work_during_an_unused_time_after_a_reset_gets_no_antigravity(self):
        self.quota("antigravity", 40, "00:10", resets="2026-12-04T01:00:00.000Z")
        self.start("idle", self.a, at="02:00")
        self.end("idle", at="03:00")
        self.quota("antigravity", 0, "05:00", resets=None)
        self.start("user", self.b, at="05:10")
        self.quota("antigravity", 8, "06:00")
        self.assertEqual((self.used("idle", "antigravity"), self.used("user", "antigravity")), (None, 8))

    def test_linked_folder_matches_both_names(self):
        link = self.tmp / "link"
        link.symlink_to(self.a)
        self.start("one", link)
        self.use(link, "02:00")
        self.use(self.a, "02:10")
        self.use("/elsewhere", "02:20", tokens=200)
        self.quota("claude", 14, "03:00")
        self.assertEqual(self.used("one"), 2)

    def test_go_and_command_code_are_separate_and_use_the_proxy_load(self):
        self.start("one", self.a)
        self.start("two", self.b)
        for sub, pct in (("opencode-go", 6), ("opencode-cc", 2)):
            self.quota(sub, 0, "00:30", window="month")
            self.use(self.a, "02:00", sub=sub, tokens=1, cost=0.3)
            self.use(self.b, "02:10", sub=sub, tokens=999, cost=0.1)
            self.quota(sub, pct, "03:00", window="month")
        self.assertAlmostEqual(self.used("one", "opencode-go", "month"), 4.5)
        self.assertAlmostEqual(self.used("one", "opencode-cc", "month"), 1.5)

    def test_antigravity_shows_an_upper_limit_and_deepseek_no_quota_data(self):
        self.quota("antigravity", 0, "00:30")
        self.start("one", self.a)
        self.use(self.a, "02:00", sub="deepseek")
        self.quota("antigravity", 5, "03:00")
        text = self.run_cli("work", "list")
        self.assertIn("antigravity at most 5.0% 7d; deepseek no quota data", text)

    def test_small_use_shows_less_than_one_percent(self):
        self.start("one", self.a)
        self.use(self.a, "02:00")
        self.assertIn("claude <1% 7d", self.run_cli("work", "list"))

    def test_estimate_is_the_median_of_finished_work_of_the_same_size(self):
        for i, (name, pct, result) in enumerate((("a1", 12, "done"), ("a2", 18, "done"), ("a3", 21, "done"),
                                                 ("a4", 61, "dropped"))):
            self.start(name, self.a, at=f"0{2 * i + 1}:00")
            self.use(self.a, f"0{2 * i + 1}:30")
            self.quota("claude", pct, f"0{2 * i + 1}:40")
            self.end(name, at=f"0{2 * i + 2}:00", result=result)
        self.assertIn("estimate from 3 finished: claude 3.0% 7d", self.start("next", self.b, at="10:00"))
        self.start("big", self.b, at="10:00", size="large")
        doc = self.doc()
        work = {w["name"]: w for w in doc["work"]}
        self.assertEqual((work["next"]["estimate"], work["big"]["estimate"]), ({"claude": {"7d": 3}}, {}))
        self.assertEqual(doc["sizes"]["small"], {"finished": 3, "estimate": {"claude": {"7d": 3}}})

    def test_list_filters_by_project_and_never_writes(self):
        self.start("one", self.a, project="p1")
        self.start("two", self.b, project="p2")
        before = self.db.read_bytes()
        self.assertEqual([w["name"] for w in self.doc("--project", "p2")["work"]], ["two"])
        self.assertEqual(self.db.read_bytes(), before)
        self.db.unlink()
        self.assertEqual(self.doc()["work"], [])
        self.assertFalse(self.db.exists())

    def test_bad_input_is_refused_and_changes_nothing(self):
        self.start("one", self.a)
        before = self.rows("select * from work")
        self.start("one", self.b, expect=3)
        self.start("Private text", self.a, expect=3)
        self.start("two", self.a, project="has space", expect=3)
        self.run_cli("work", "start", "--name", "two", "--project", "p", "--size", "small",
                     "--folder", self.tmp / "absent", expect=3)
        self.run_cli("work", "start", "--name", "two", "--project", "p", "--size", "small",
                     "--folder", self.a, "--at", "2999-01-01T00:00:00Z", expect=3)
        self.end("absent", expect=3)
        self.end("one", at="00:30", expect=3)
        self.assertEqual(self.rows("select * from work"), before)
        self.end("one")
        self.end("one", expect=3)


class OpenCodeFolders(Case):
    def test_sync_reads_session_v2_and_fills_only_empty_folders(self):
        oc = self.tmp / "oc.db"
        with contextlib.closing(sqlite3.connect(oc)) as c:
            for table in ("session", "session_v2"):
                c.execute(f"create table {table} (id text primary key, directory text)")
            c.execute("insert into session values ('old', '/work/old')")
            c.execute("insert into session_v2 values ('new', '/work/new')")
            c.commit()
        self.run_cli("report")
        with contextlib.closing(sqlite3.connect(self.db)) as c:
            for key, source, session, project in (("1", "opencode", "old", None), ("2", "opencode", "new", None),
                                                  ("3", "opencode-v2", "new", None), ("4", "opencode", "gone", None),
                                                  ("5", "opencode", "new", "/kept"), ("6", "manual", "new", None)):
                c.execute("insert into usage (source,key,ts,subscription,session,project)"
                          " values (?,?,'2026-11-10T00:00:00.000Z','opencode-go',?,?)", (source, key, session, project))
            c.commit()
        proxy = self.tmp / "proxy.sqlite"
        with contextlib.closing(sqlite3.connect(proxy)) as c:
            c.execute("create table requests (id integer primary key, started_at text, session_key text, agent text,"
                      " requested_model text, logical_model text, backend text, fresh_in int, cache_read int,"
                      " cache_write int, output int)")
            c.execute("insert into requests values (5,?,'gone','a','m',null,'go',1,1,1,1)", (iso(utcnow()),))
            c.commit()
        with contextlib.closing(sqlite3.connect(proxy)) as c:
            c.execute("insert into requests values (6,?,'new','a','m',null,'go',1,1,1,1)", (iso(utcnow()),))
            c.commit()
        with contextlib.closing(sqlite3.connect(self.db)) as c:
            c.execute("update usage set key='6' where key='5'")
            c.commit()
        self.sync("--proxy", proxy, "--opencode-db", oc, expect=3)  # this fixture has no session_message table
        self.assertEqual({r["key"]: r["project"] for r in self.rows() if r["source"] != "manual"},
                         {"1": "/work/old", "2": "/work/new", "3": "/work/new", "4": None, "5": None, "6": "/kept"})


if __name__ == "__main__":
    unittest.main()
