#!/usr/bin/env python3
"""Offline tests for candidate identity, path safety and no-change detection."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("verify-candidate.py").resolve()
APP = "io.github.owner.App"


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.candidate = self.root / "candidate"
        self.candidate.mkdir()
        (self.root / "manifests").mkdir()
        self.config = {"apps": [{"id": APP, "branch": "stable", "manifest": f"manifests/{APP}.json", "runtime": "org.gnome.Platform//50", "arches": ["x86_64"]}]}
        self.manifest = {"app-id": APP, "runtime": "org.gnome.Platform", "runtime-version": "50"}
        self.write(self.root / "aetherpak.yaml", self.config)
        self.write(self.root / f"manifests/{APP}.json", self.manifest)

    def write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))

    def run_gate(self, *args, success=True):
        output = self.root / "output"
        output.write_text("")
        result = subprocess.run([sys.executable, str(SCRIPT), "candidate", *args], cwd=self.root,
                                env={**os.environ, "GITHUB_OUTPUT": str(output)}, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return output.read_text()

    def test_no_change(self):
        self.write(self.candidate / "aetherpak.yaml", self.config)
        self.assertEqual(self.run_gate("--check"), "changed=false\n")

    def test_changed_manifest(self):
        manifest = {**self.manifest, "command": "app"}
        self.write(self.candidate / f"manifests/{APP}.json", manifest)
        self.assertEqual(self.run_gate("--check"), "changed=true\n")
        self.run_gate("--prepare", "prepared")
        self.assertEqual(json.loads((self.root / f"prepared/manifests/{APP}.json").read_text()), manifest)

    def test_unexpected_path(self):
        self.write(self.candidate / "workflow.json", {})
        self.run_gate("--check", success=False)

    def test_symlink(self):
        (self.candidate / "aetherpak.yaml").symlink_to(self.root / "aetherpak.yaml")
        self.run_gate("--check", success=False)

    def test_unsupported_architecture(self):
        self.config["apps"][0]["arches"] = ["aarch64"]
        self.write(self.candidate / "aetherpak.yaml", self.config)
        self.run_gate("--prepare", "prepared", success=False)

    def test_wrong_identity(self):
        self.write(self.candidate / f"manifests/{APP}.json", {**self.manifest, "app-id": "io.github.owner.Other"})
        self.run_gate("--prepare", "prepared", success=False)

    def test_native_plan_optional_linter(self):
        other = "io.github.owner.Other"
        apps = [APP, other]
        self.write(self.root / "aetherpak.yaml", {"apps": apps})
        self.write(self.root / "fixture.json", {"matrix-manifest": [
            {"app-id": app, "arch": "x86_64", "branch": "stable",
             "manifest": f"manifests/{app}.json",
             **({"run-linter": True} if app == other else {})}
            for app in apps], "matrix-bundle": []})
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        for name, script in {
            "aetherpak": '#!/bin/bash\nset -e\nif [[ "$1" == plan ]]; then cat fixture.json; else printf "%s\\n" "$*" >> build.log; fi\n',
            "flatpak": '#!/bin/bash\nset -e\nif [[ "$1" == info ]]; then ref="${!#}"; printf "app/%s/x86_64/%s\\n" "${ref%//*}" "${ref#*//}"; fi\n',
        }.items():
            exe = bin_dir / name
            exe.write_text(script)
            exe.chmod(0o755)
        result = subprocess.run(["bash", str(SCRIPT.with_name("build-candidate.sh"))],
                                cwd=self.root, env={**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}"},
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        commands = (self.root / "build.log").read_text().splitlines()
        self.assertEqual(len(commands), 2)
        self.assertNotIn("--run-linter", commands[0])
        self.assertIn("--run-linter", commands[1])


if __name__ == "__main__":
    unittest.main()
