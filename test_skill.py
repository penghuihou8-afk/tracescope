"""Offline regression tests. Run python3 -B -m unittest -v from the skill root."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent


def module(skill):
    spec = importlib.util.spec_from_file_location(
        skill, root / "scripts" / "analyze.py"
    )
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


trace = module("analyzer")


def cli(mod, *args):
    return run(
        [sys.executable, "-B", mod.__file__, *map(str, args)],
        capture_output=True,
        text=True,
    )


class Skills(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def write(self, relative, value):
        path = self.base / relative
        path.parent.mkdir(exist_ok=True)
        path.write_text(
            value if isinstance(value, str) else json.dumps(value), encoding="utf8"
        )
        return path

    def invoke(self, mod, *args):
        res = cli(mod, *args)
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout)

    def test_demos(self):
        for mod in [trace]:
            page = self.base / (mod.__name__ + ".html")
            self.invoke(mod, "--demo", "--html", page)
            self.assertIn("SYNTHETIC EXAMPLE", page.read_text())
            self.assertIn("Content-Security-Policy", page.read_text())

    def test_no_overwrite(self):
        f = self.write("file", "safe")
        self.assertEqual(cli(trace, "--demo", "--html", f).returncode, 2)
        self.assertEqual(f.read_text(), "safe")

    def test_overlap(self):
        result = trace.analyze(trace.sample()[:3])
        self.assertEqual((result["wall_ms"], result["summed_ms"]), (10000, 23000))
        self.assertEqual(result["spans"][0]["self_ms"], 1000)
        self.assertEqual(result["spans"][0]["repeated_ms"], 4000)

    def test_trace_bad(self):
        for fields in [
            dict(parentId="c"),
            dict(id="b"),
            dict(parentId="x"),
            dict(endMs=-1),
        ]:
            data = trace.sample()
            data[0].update(fields)
            with self.assertRaises(ValueError):
                trace.analyze(data)

    def test_otlp(self):
        x = dict(
            traceId="1",
            spanId="r",
            name="read",
            startTimeUnixNano="1000000",
            endTimeUnixNano="5000000",
            status={"code": 2},
        )
        result = trace.analyze({"resourceSpans": [{"scopeSpans": [{"spans": [x]}]}]})
        self.assertEqual((result["wall_ms"], result["errors"]), (4, 1))

    def test_tokens(self):
        data = trace.sample()
        data[4].update(retryOf="c", inputTokens=35, outputTokens=3)
        r = trace.analyze(data)
        self.assertEqual(r["explicit_retries"], 1)
        self.assertEqual(r["reported_tokens"]["outputTokens"]["reported"], 3)

    def test_cross_format(self):
        r = self.invoke(
            trace,
            root / "examples/agent.jsonl",
            "--before",
            root / "examples/baseline.csv",
            "--rates",
            "1",
            "2",
        )
        self.assertEqual(r["delta_ms"], -2500)
        self.assertEqual(r["reported_cost_usd"], 0.00035)
        self.assertEqual(r["explicit_retries"], 1)

    def test_clipped_children(self):
        rows = trace.sample()[:3]
        rows[1]["startMs"] = -500
        r = trace.analyze(rows)
        self.assertTrue(r["warnings"])
        self.assertEqual(r["spans"][0]["self_ms"], 1000)

    def test_name_alias(self):
        self.assertNotIn(
            "Call model", json.dumps(self.invoke(trace, "--demo", "--anonymous"))
        )

    def test_no_pricing(self):
        self.assertEqual(cli(trace, "--demo", "--rates", "1", "2").returncode, 2)


if __name__ == "__main__":
    unittest.main()
