"""Data contracts for the analyzer and the published example fixture."""

import json
import re
import tempfile
import unittest
from pathlib import Path
from test_skill import trace, cli, root


class Analysis(unittest.TestCase):
    def test_rollups(self):
        data = trace.sample()[:2]
        for x in data:
            x.update(inputTokens=150, outputTokens=50)
        r = trace.analyze(data)
        trace.price(r, [1, 2])
        self.assertEqual(r["reported_cost_usd"], 0.00025)
        self.assertEqual(r["reported_tokens"]["inputTokens"]["raw"], 300)
        self.assertEqual([x["code"] for x in r["issues"]], ["rollup"])

    def test_conflict(self):
        for a, b in [(1, 2), (2, 1), (2, 2)]:
            data = trace.sample()[:2]
            data[0].update(inputTokens=a, outputTokens=b)
            data[1].update(inputTokens=1, outputTokens=1)
            r = trace.analyze(data)
            trace.price(r, [1, 2])
            self.assertTrue(r["ambiguous"])
            self.assertNotIn("reported_cost_usd", r)
            self.assertEqual([x["code"] for x in r["issues"]], ["counter_conflict"])

    def test_different_reporters(self):
        data = trace.sample()[:2]
        data[0]["inputTokens"] = 20
        data[1]["outputTokens"] = 30
        r = trace.analyze(data)
        trace.price(r, [1, 2])
        self.assertNotIn("reported_cost_usd", r)

    def test_retry_and_repeat(self):
        data = trace.sample()
        r = trace.analyze(data)
        self.assertEqual(r["explicit_retries"], 0)
        self.assertTrue(any(x["code"] == "repeat" for x in r["issues"]))
        data[3]["retryOf"] = "d"
        with self.assertRaises(ValueError):
            trace.analyze(data)

    def test_dependency(self):
        data = trace.ingest(root / "examples/join.json")
        self.assertEqual(trace.analyze(data)["chains"], [dict(parent=0, path=[1, 3])])
        for bad in [["side"], ["missing"], ["root"], ["retrieval"] * 2]:
            data["spans"][3]["dependsOn"] = bad
            with self.assertRaises(ValueError):
                trace.analyze(data)

    def test_nearest_rank(self):
        rows = [
            dict(ms=i, success=None, errors=0, usd=None, output=None)
            for i in range(1, 21)
        ]
        self.assertIsNone(trace.summary(rows[:-1])["p95"])
        self.assertEqual(trace.summary(rows)["p95"], 19)
        self.assertEqual(trace.summary(rows)["p50"], 10)

    def test_folder_delivery(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            cur = p / "current"
            cur.mkdir()
            for n, v in enumerate([True, None, False]):
                data = dict(spans=[dict(id="a", startMs=0, endMs=n)], success=v)
                (cur / f"{n}.json").write_text(json.dumps(data))
            out = p / "output"
            args = (cur, "--before", root / "examples/run.json", "--out", out)
            res = cli(trace, *args)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(len(list(out.iterdir())), 6)
            r = json.loads((out / "metrics.json").read_text())
            stats = r["groups"][1]["stats"]
            self.assertEqual(
                (r["run"], stats["labeled"], stats["success"]), (3, 2, 0.5)
            )
            self.assertEqual(cli(trace, *args).returncode, 2)

    def test_otlp_precision(self):
        row = dict(
            traceId="1",
            spanId="a",
            name="read",
            startTimeUnixNano="1700000000000000000",
            endTimeUnixNano="1700000000000000001",
            attributes=[
                dict(key="gen_ai.usage.input_tokens", value=dict(intValue="2"))
            ],
        )
        r = trace.analyze(dict(resourceSpans=[dict(scopeSpans=[dict(spans=[row])])]))
        self.assertEqual(r["wall_ms"], 0.000001)
        self.assertEqual(r["spans"][0]["inputTokens"], 2)

    def test_safe_export(self):
        rows = [
            dict(
                id="private-id",
                name="=2+2</script>",
                startMs=0,
                endMs=1,
                prompt="private-prompt",
            )
        ]
        r = trace.analyze(rows)
        self.assertNotIn("=2+2</script>", trace.report(r))
        self.assertIn("'=2+2", trace.csv_text(["name"], r["spans"]))
        anon = json.dumps(trace.analyze(rows, {}))
        for word in ("private-id", "=2+2", "private-prompt"):
            self.assertNotIn(word, anon)

    def test_public_fixture(self):
        page = (root / "examples/report.html").read_text(encoding="utf-8")
        r = json.loads(re.search(r'id="data"[^>]*>(.*?)</script>', page, re.S)[1])
        self.assertEqual((len(r["spans"]), len(r["alternate"]["spans"])), (12, 13))
        self.assertEqual(
            sum(x["reported"] for x in r["reported_tokens"].values()), 3280
        )
        self.assertEqual(sum(x["raw"] for x in r["reported_tokens"].values()), 9840)
        self.assertEqual([g["stats"]["n"] for g in r["groups"]], [500, 500, 200, 200])
        for g in r["groups"]:
            self.assertEqual(g["stats"], trace.summary(g["runs"]))
            self.assertIsNone(g["stats"]["success"])
            self.assertIsNone(g["stats"]["avg_usd"])
