"""Routing decisions and ownership boundaries, with no dependency on installed plugins."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from resolve_skills import ROOT, LOCAL, load, read_project, resolve, selection
from test_adopt import adopt, upgrade, FACTS, run_checker_in


class Routing(unittest.TestCase):
    def setUp(self):
        self.skills, _ = load()

    def route(self, stage, intent, provider, project=None, requested=()):
        return resolve(self.skills, project or {}, stage, [intent], [provider], requested)

    def test_timing_and_availability(self):
        self.assertEqual(self.route("plan", "ui-design", "ui-design")[0]["action"], "apply")
        self.assertEqual(self.route("failure", "ui-design", "ui-design"), [])
        row = self.route("failure", "unknown-failure", "other")[0]
        self.assertEqual((row["action"], row["fallback"]), ("fallback", ".ai/LOOP.md"))
        self.assertEqual(self.route("verify", "delivery", "verification-before-completion")[0]["action"], "apply")

    def test_profile_and_intent_both_matter(self):
        project = {"profiles": ["game", "web"]}
        self.assertEqual(self.route("plan", "balance", "game-design"), [])
        self.assertEqual(self.route("plan", "balance", "game-design", project)[0]["action"], "apply")
        self.assertEqual(self.route("plan", "balance", "other", project)[0]["action"], "unavailable")
        self.assertEqual(self.route("verify", "public-page", "seo-audit", project)[0]["action"], "recommend")
        self.assertEqual(self.route("plan", "balance", "game-design", {"enable": ["game-design"]})[0]["action"], "apply")
        self.assertEqual(resolve(self.skills, project, "plan", [], ["game-design"]), [])

    def test_no_unrequested_automation(self):
        self.assertEqual(self.route("plan", "automatic-development", "auto-dev", {"enable": ["auto-dev"]}), [])
        self.assertEqual(self.route("plan", "automatic-development", "auto-dev",
                                    requested=["auto-dev"])[0]["action"], "apply")
        self.assertEqual(self.route("plan", "authorized-product-analysis", "rea"), [])
        self.assertEqual(self.route("plan", "authorized-product-analysis", "rea", {"explicit_only": ["rea"]}), [])
        self.assertEqual(self.route("plan", "authorized-product-analysis", "rea", {"disable": ["rea"]}, ["rea"]), [])
        self.assertEqual(resolve(self.skills, {}, "plan", [], ["rea"], ["rea"])[0]["action"], "approval")
        self.skills["rea"]["mode"] = "approval"
        self.assertEqual(resolve(self.skills, {}, "plan", ["authorized-product-analysis"],
                                 ["rea"], ["rea"], rea_need="missing source")[0]["action"], "approval")

    def test_rea_requires_a_gap_even_when_requested(self):
        for provider in ("rea", "reverse-engineer-anything"):
            for stage in ("plan", "implement", "failure", "verify"):
                def route(project, intents, gap, requested=("rea",)):
                    return resolve(self.skills, project, stage, intents, [provider], requested, rea_need=gap)
                auth = ["authorized-product-analysis"]
                self.assertEqual(route({}, auth, "  "), [])
                self.assertEqual(route({}, [], "no source")[0]["action"], "approval")
                self.assertEqual(route({}, auth, "no source")[0]["action"], "recommend")
                self.assertEqual(route({"disable": ["rea"]}, auth, "no source"), [])
                self.assertEqual(route({"explicit_only": ["rea"]}, auth, "no source", ()), [])
                if stage == "plan":
                    self.assertEqual(route({}, auth, "no source", ())[0]["action"], "recommend")

    def test_unknown_intent_fails(self):
        with self.assertRaises(ValueError):
            self.route("plan", "typo", "rea")

    def test_explanations_preserve_approval_and_override_gates(self):
        settings = {"enable": ["auto-dev"], "disable": ["debug"]}
        report = resolve(self.skills, settings, "plan", ["automatic-development"],
                         ["rea", "auto-dev"], ["rea", "debug"], explain=True)
        reasons = {item["skill"]: item["reason"] for item in report["skipped"]}
        self.assertIn("disabled", reasons["debug"])
        self.assertIn("explicit", reasons["auto-dev"])
        row, = report["routes"]
        self.assertEqual((row["skill"], row["action"]), ("rea", "approval"))
        self.assertIn("authorization", row["reason"])


class Adoption(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.target = Path(directory.name)
        code, out = adopt(self.target, FACTS)
        self.assertEqual(code, 0, out)

    def cli(self, *args):
        command = [sys.executable, "-I", self.target / ".ai/tools/resolve_skills.py", *args]
        run = subprocess.run(command, cwd=self.target, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_detection_is_live_and_manual_empty_profiles_win(self):
        local = self.target / LOCAL
        local.write_text('disable = ["seo"]')
        args = ("plan", "--intent", "balance", "--available", "game-design")
        self.assertEqual(self.cli(*args), [])
        (self.target / "project.godot").touch()
        (self.target / "project_profiles.py").write_text("raise AssertionError")
        view = self.cli("list")
        self.assertEqual(view["project"], {"disable": ["seo"]})
        self.assertEqual(view["selection"]["source"], "detected")
        self.assertIn("project.godot", view["selection"]["evidence"]["game"])
        self.assertIn("game", view["missing_modules"])
        self.assertTrue(view["warnings"])
        row, = self.cli(*args)
        self.assertEqual(row, dict(skill="game-design", action="apply",
                                   provider="game-design", fallback=None))
        report = self.cli(*args, "--explain")
        self.assertIn("game", report["routes"][0]["reason"])
        self.assertEqual(report["policies"], [])
        local.write_text('modules = []')
        self.assertEqual(self.cli(*args), [row])
        self.assertEqual(self.cli("list")["missing_modules"], [])
        self.assertEqual(self.cli("list")["selection"]["module_source"], "manual")
        local.write_text('profiles = []')
        self.assertEqual(self.cli(*args), [])
        with patch("project_profiles.detect", side_effect=AssertionError):
            self.assertEqual(selection(self.target, load(self.target)[1]),
                             dict(source="manual", evidence={}, profiles=[], modules=[], module_source="profiles"))
            local.write_text('modules = ["game"]')
            self.assertEqual(load(self.target)[1], {"modules": ["game"]})

    @unittest.skipUnless((ROOT / "LESSONS_FROM_PRACTICE.md").exists(),
                         "only the set's home ships every policy")
    def test_policy_only_intents_respect_selected_modules_and_stage(self):
        (self.target / LOCAL).write_text('profiles=[]\nmodules=["backend", "mobile"]')
        code, out = upgrade(self.target)
        self.assertEqual(code, 0, out)
        self.assertCountEqual(self.cli("list")["available_modules"], ["backend", "mobile"])
        for intent, name in (("api-change", "backend"), ("mobile-flow", "mobile")):
            self.assertIn(intent, self.cli("list")["policy_tags"][name]["intents"])
            args = ("--intent", intent, "--explain")
            report = self.cli("plan", *args)
            self.assertEqual(report["routes"], [])
            policy, = report["policies"]
            self.assertEqual(policy["module"], name)
            self.assertTrue(policy["guidance"])
            self.assertEqual(self.cli("failure", *args)["policies"], [])
        (self.target / LOCAL).write_text('modules=[]')
        self.assertEqual(self.cli("plan", "--intent", "api-change", "--explain")["policies"], [])

    def test_project_settings_reject_linked_and_oversized_inputs(self):
        local = self.target / LOCAL
        other = self.target / "other.toml"
        other.write_text('profiles=["web"]')
        local.symlink_to(other)
        with self.assertRaises(ValueError):
            read_project(self.target)
        local.unlink()
        local.write_text(" " * 65537)
        with self.assertRaises(ValueError):
            read_project(self.target)

    def test_declaration_is_checked_preserved_and_private_to_this_project(self):
        path = self.target / ".ai/chancellor.toml"
        text = ('[subscription]\nsource="linjingzhu/ai-chancellor"\nchannel="stable"\n'
                'repository="owner/example"\nenabled=false\n')
        path.write_text(text)
        code, out = upgrade(self.target)
        self.assertEqual(code, 0, out)
        self.assertEqual(path.read_text(), text)
        self.assertNotIn(".ai/chancellor.toml", (self.target / ".ai/set.lock").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            command = [sys.executable, self.target / ".ai/tools/adopt.py", "--into", tmp]
            for key, value in FACTS.items():
                command.extend(["--set", f"{key}={value}"])
            run = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertFalse((Path(tmp) / ".ai/chancellor.toml").exists())
        for bad in ('enabled="false"', 'channel="next"', 'repository="owner/.."',
                    'source="other/set"', 'extra=true'):
            with self.subTest(bad=bad):
                key = bad.split("=")[0]
                path.write_text("\n".join(line for line in text.splitlines()
                                          if not line.startswith(key + "=")) + "\n" + bad)
                code, out = run_checker_in(self.target)
                self.assertEqual(code, 1, out)
                self.assertIn("[FAIL] subscription declaration", out)

    def test_feedback_respects_declared_scope_and_disable(self):
        path = self.target / ".ai/chancellor.toml"
        text = ('[subscription]\nsource="linjingzhu/ai-chancellor"\nchannel="stable"\n'
                'repository="owner/example"\nenabled=true\n')
        path.write_text(text)
        command = [sys.executable, "-I", self.target / ".ai/tools/feedback.py"]
        def cli(*args):
            return subprocess.run([*command, *args], capture_output=True, text=True)
        self.assertNotEqual(cli("enable", "owner/other").returncode, 0)
        self.assertIn('"enabled": true', cli("enable", "owner/example").stdout)
        path.write_text(text.replace("true", "false"))
        result = cli("record", "--scope", "routing", "--outcome", "missed")
        self.assertIn('"enabled": false', result.stdout)
        self.assertFalse(list((self.target / ".ai/reports/feedback").glob("*.json")))
        path.write_text("invalid")
        self.assertIn('"enabled": false', cli("disable").stdout)

    def test_subscriber_profile_not_copied_to_another_project(self):
        (self.target / LOCAL).write_text('profiles = ["game"]')
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, self.target / ".ai/tools/adopt.py", "--into", tmp]
            for key, value in FACTS.items():
                cmd.extend(["--set", f"{key}={value}"])
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse((Path(tmp) / LOCAL).exists())

    def test_local_profile_survives_upgrade_and_does_not_travel(self):
        local = self.target / LOCAL
        self.assertFalse(local.exists())
        self.assertFalse((self.target / "strategy").exists())
        self.assertFalse((self.target / ".chancellor").exists())
        data = 'profiles = ["game"]\nmodules = []\n'
        local.write_text(data)
        code, out = upgrade(self.target)
        self.assertEqual(code, 0, out)
        self.assertEqual(local.read_text(), data)
        self.assertNotIn(LOCAL, (self.target / ".ai/set.lock").read_text())
        self.assertEqual(load(self.target)[1], {"profiles": ["game"], "modules": []})

    def test_check_catches_invalid_configuration(self):
        local = self.target / LOCAL
        for bad in ('profiles=["bad"]', 'enable=["rea"]\ndisable=["rea"]',
                    'modules=["bad"]', 'modules=["web", "web"]', 'modules="game"',
                    'enable="rea"', 'profiles=["game", "game"]', 'unknown=true'):
            with self.subTest(bad=bad):
                local.write_text(bad)
                code, out = run_checker_in(self.target)
                self.assertEqual(code, 1)
                self.assertIn("[FAIL] skill routing", out)

    def test_auto_dev_cannot_be_implicitly_enabled(self):
        registry = self.target / ".ai/skills.toml"
        registry.write_text(registry.read_text().replace('mode = "explicit"', 'mode = "automatic"'))
        with self.assertRaisesRegex(ValueError, "auto-dev"):
            load(self.target)

    @unittest.skipUnless((ROOT / "LESSONS_FROM_PRACTICE.md").exists(), "home ships both harnesses")
    def test_both_skill_entry_points_are_delivered(self):
        manifests = []
        for folder in (".agents", ".claude"):
            path = self.target / folder / "skills/chancellor/SKILL.md"
            manifests.append(path.read_text())
        self.assertEqual(manifests[0], manifests[1])
        metadata = manifests[0].split("---", 2)[1]
        self.assertIn("name: chancellor", metadata)
        self.assertNotIn("Use when addressed as 승상", metadata)
        self.assertIn("승상 alone", metadata)


if __name__ == "__main__":
    unittest.main(verbosity=2)
