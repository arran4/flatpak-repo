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


if __name__ == "__main__":
    unittest.main()
