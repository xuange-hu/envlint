import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).parent / "fixtures"


def run(*args, cwd=None):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, "-m", "envlint", *args],
        capture_output=True, text=True, encoding="utf-8", env=env,
        cwd=str(cwd or ROOT),
    )


class Cli(unittest.TestCase):
    def test_text_exit_code_zero_when_fail_on_none(self):
        result = run("scan", str(FIXTURES), "--fail-on", "none")
        self.assertEqual(result.returncode, 0)
        self.assertIn("17 findings", result.stdout)

    def test_exit_code_one_when_errors_present(self):
        self.assertEqual(run("scan", str(FIXTURES)).returncode, 1)

    def test_clean_file_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".env").write_text("TAG=v1\n")
            self.assertEqual(run("scan", tmp).returncode, 0)

    def test_json_is_a_document_per_file(self):
        result = run("scan", str(FIXTURES), "--format", "json", "--fail-on", "none")
        payload = json.loads(result.stdout)
        self.assertEqual(payload["tool"], "envlint")
        self.assertEqual(len(payload["files"]), 2)

    def test_sarif_has_results_and_rules(self):
        result = run("scan", str(FIXTURES), "--format", "sarif", "--fail-on", "none")
        doc = json.loads(result.stdout)
        run0 = doc["runs"][0]
        self.assertEqual(doc["version"], "2.1.0")
        self.assertTrue(run0["results"])
        self.assertEqual({rule["id"] for rule in run0["tool"]["driver"]["rules"]},
                         {item["ruleId"] for item in run0["results"]})
        self.assertTrue(all(item["locations"] for item in run0["results"]))

    def test_no_files_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(run("scan", tmp).returncode, 2)

    def test_baseline_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            baseline = Path(tmp) / "baseline.json"
            written = run("scan", str(FIXTURES), "--write-baseline", str(baseline))
            self.assertEqual(written.returncode, 0)
            self.assertTrue(baseline.exists())
            again = run("scan", str(FIXTURES), "--baseline", str(baseline), "--fail-on", "error")
            self.assertEqual(again.returncode, 0)
            self.assertIn("suppressed by baseline", again.stdout)

    def test_example_file_is_not_compared_to_itself(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / ".env").write_text("TAG=v1\n")
            (directory / ".env.example").write_text("TAG=\n")
            result = run("scan", str(directory), "--format", "json", "--fail-on", "none")
            payload = json.loads(result.stdout)
            example = [doc for doc in payload["files"] if doc["file"].endswith(".env.example")][0]
            self.assertEqual(example["findings"], [])

    def test_rules_listing(self):
        result = run("rules", "--format", "json")
        rules = json.loads(result.stdout)
        self.assertEqual(len(rules), 13)
        self.assertEqual({item["id"] for item in rules} & {"ENV001", "ENV011", "ENV030"}, {"ENV001", "ENV011", "ENV030"})

    def test_check_ignored_reports_tracked_env_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            env_file = repo / ".env"
            env_file.write_text("TAG=v1\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
            subprocess.run(["git", "add", ".env"], cwd=tmp, check=True)
            result = run("scan", str(env_file), "--check-ignored", "--format", "json", "--fail-on", "none", cwd=repo)
            payload = json.loads(result.stdout)
            self.assertIn("ENV030", {item["ruleId"] for item in payload["findings"]})
            plain = run("scan", str(env_file), "--format", "json", "--fail-on", "none", cwd=repo)
            self.assertNotIn("ENV030", {item["ruleId"] for item in json.loads(plain.stdout)["findings"]})

    def test_check_ignored_is_silent_outside_a_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text("TAG=v1\n", encoding="utf-8")
            result = run("scan", str(env_file), "--check-ignored", "--format", "json", "--fail-on", "none", cwd=tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["findings"], [])

    def test_check_ignored_accepts_an_ignored_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            env_file = repo / ".env"
            env_file.write_text("TAG=v1\n", encoding="utf-8")
            (repo / ".gitignore").write_text(".env\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
            result = run("scan", str(env_file), "--check-ignored", "--format", "json", "--fail-on", "none", cwd=repo)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("ENV030", {item["ruleId"] for item in json.loads(result.stdout)["findings"]})


if __name__ == "__main__":
    unittest.main()
