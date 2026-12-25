import json
import os
import shutil
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/harness-init/scripts/discover_labels.py"
cli = runpy.run_path(str(SCRIPT))


class Bootstrap(unittest.TestCase):
    def test_discovery(self):
        def read(*args):
            if args[0] == "git":
                return "git@github.com:org/demo.git"
            if args[1] == "api":
                self.assertIn("repos/org/demo/labels?per_page=100", args)
                return json.dumps([[{"name": "feature"}], [{"name": "type: Bug"},
                    {"name": "broken", "description": "Something isn't working"}]])
            self.assertIn("github.com/org/demo", args)
            return json.dumps([{"labels": [{"name": "feature"}, {"name": "type: Bug"}]}])
        with patch.dict(cli["discover"].__globals__, read=read):
            report = cli["discover"](cli["repository"]())
        self.assertEqual(report["sample"], 1)
        self.assertEqual([(r["name"], r["count"], r["reason"]) for r in report["labels"]],
                         [("type: Bug", 1, "name"), ("broken", 0, "description"), ("feature", 1, None)])

    @unittest.skipUnless(shutil.which("apm"), "APM CLI required")
    def test_project_setup_and_frozen_restore(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            env = dict(os.environ, HOME=temp, APM_HOME=str(root / ".apm-local"))
            hub = root / "hub"
            shutil.copytree(ROOT / "skills", hub / "skills")
            shutil.copy(ROOT / "apm.yml", hub)
            project = root / "project"
            project.mkdir()
            restored = root / "restored"
            restored.mkdir()

            def apm(folder, *args, success=True):
                result = subprocess.run(["apm", *args], cwd=folder, env=env,
                                        capture_output=True, text=True, timeout=60)
                self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)

            apm(project, "install", "../hub", "--skill", "harness-init", "--target", "codex")
            self.assertEqual([p.name for p in (project / ".agents/skills").iterdir()], ["harness-init"])
            apm(project, "install", "../hub", "--skill", "change", "--skill", "bug-sweep")
            apm(project, "install", "--mcp", "example", "--url", "https://example.invalid/mcp",
                "--transport", "http")
            apm(project, "install", "--frozen")
            apm(project, "audit", "--ci")
            shutil.copy(project / "apm.yml", restored)
            apm(restored, "install", "--frozen", success=False)
            self.assertFalse((restored / "apm.lock.yaml").exists())
            shutil.copy(project / "apm.lock.yaml", restored)
            apm(restored, "install", "--frozen")
            self.assertEqual((restored / "apm.lock.yaml").read_bytes(),
                             (project / "apm.lock.yaml").read_bytes())
            for skill in ("harness-init", "change", "bug-sweep"):
                self.assertTrue((restored / ".agents/skills" / skill / "SKILL.md").is_file())
            self.assertIn("https://example.invalid/mcp", (restored / ".codex/config.toml").read_text())

            # Two independent Git checkouts use the same team settings.
            shared = ("apm.yml", "apm.lock.yaml", "agent-harness.yml")
            for folder, model in [(project, "model-a"), (restored, "model-b")]:
                subprocess.run(["git", "init", "-q"], cwd=folder, env=env, check=True)
                (folder / "agent-harness.yml").write_text("version: 1\nsweep:\n  labels: [bug]\n")
                with (folder / ".git/info/exclude").open("a") as exclude:
                    exclude.write("\n/agent-harness.local.yml\n")
                (folder / "agent-harness.local.yml").write_text(
                    f"version: 1\nexecution:\n  triage:\n    model: {model}\n")
                subprocess.run(["git", "check-ignore", "-q", "agent-harness.local.yml"],
                               cwd=folder, env=env, check=True)

            before = {name: (restored / name).read_bytes() for name in shared}
            apm(restored, "targets", "add", "--local", "claude")
            apm(restored, "install", "--frozen", "--target", "codex,claude")
            self.assertTrue((restored / ".claude/skills/harness-init/SKILL.md").is_file())
            self.assertFalse((project / ".claude/skills/harness-init/SKILL.md").exists())
            self.assertFalse((restored / ".mcp.json").exists())
            for name in shared:
                for folder in (project, restored):
                    self.assertEqual((folder / name).read_bytes(), before[name])

            apm(restored, "targets", "add", "claude")
            apm(restored, "install")
            apm(restored, "install", "--frozen")
            self.assertIn("https://example.invalid/mcp", (restored / ".mcp.json").read_text())
            self.assertIn("model-b", (restored / "agent-harness.local.yml").read_text())
