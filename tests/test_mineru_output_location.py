from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "tools/run_mineru_production.py"

# Run the real command-line entry point in a fresh process, replacing only MinerU.
# The independent marker proves rejected paths never reach the backend.
FAKE_BACKEND_CLI = r"""
import os
from pathlib import Path
import runpy
import subprocess
import sys

class FakeProcess:
    pid = 12345
    def wait(self, timeout=None):
        return 0

def fake_popen(command, **kwargs):
    Path(os.environ["MINERU_TEST_MARKER"]).write_text("called", encoding="utf-8")
    raw = Path(command[command.index("-o") + 1])
    (raw / "paper.md").write_text("converted body", encoding="utf-8")
    return FakeProcess()

subprocess.Popen = fake_popen
sys.argv = sys.argv[1:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
runpy.run_path(sys.argv[0], run_name="__main__")
"""


class MineruOutputLocationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.vault = self.base / "ResearchVault"
        self.vault.mkdir()
        self.source = self.base / "source.pdf"
        self.source.write_bytes(b"original PDF bytes")
        self.mineru = self.base / "mineru.exe"
        self.mineru.write_bytes(b"fake executable marker")
        self.marker = self.base / "backend-called"
        self.config = self.base / "config.toml"

    def configure(self, *, vault=True, archive=None):
        values = {}
        if vault:
            values["vault_root"] = self.vault.as_posix()
        if archive is not None:
            values["archive_root"] = archive.as_posix()
        self.config.write_text(
            "[paths]\n" + "".join(f"{key} = {json.dumps(value)}\n" for key, value in values.items()),
            encoding="utf-8",
        )

    def run_cli(self, output=None):
        env = os.environ.copy()
        for key in (
            "RESEARCHVAULT_ROOT", "RESEARCHVAULT_ARCHIVE_ROOT", "RESEARCHVAULT_CONFIG",
            "ZOTERO_DATA_DIR", "MINERU_EXECUTABLE",
        ):
            env.pop(key, None)
        env["MINERU_TEST_MARKER"] = str(self.marker)
        args = [
            sys.executable, "-c", FAKE_BACKEND_CLI, str(RUNNER),
            "--input", str(self.source), "--mineru", str(self.mineru),
            "--config", str(self.config),
        ]
        if output is not None:
            args.extend(["--output", str(output)])
        return subprocess.run(args, env=env, capture_output=True, text=True, check=False)

    def snapshot(self):
        return {
            path.relative_to(self.base).as_posix(): path.read_bytes() if path.is_file() else None
            for path in self.base.rglob("*")
        }

    def assert_rejected_without_writes(self, output=None):
        before = self.snapshot()
        result = self.run_cli(output)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("staging output must be separate from the formal Vault", result.stderr)
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.snapshot(), before)

    def assert_success(self, output=None):
        result = self.run_cli(output)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], "MINERU_COMPLETED_CLEAN")
        actual = Path(report["output"])
        self.assertTrue(self.marker.is_file())
        self.assertEqual((actual / "raw/paper.md").read_text(encoding="utf-8"), "converted body")
        self.assertEqual(self.source.read_bytes(), b"original PDF bytes")
        self.assertEqual((actual / "input/input.pdf").read_bytes(), self.source.read_bytes())
        self.assertEqual(
            json.loads((actual / "production-status.json").read_text(encoding="utf-8"))["final_status"],
            "MINERU_COMPLETED_CLEAN",
        )
        return actual

    def test_explicit_outputs_overlapping_vault_are_rejected_before_writes(self):
        self.configure()
        for output in (
            self.vault / "04resources/mineru/run",
            self.vault,
            self.base,
            self.vault / "intermediate/../03fulltext/run",
        ):
            with self.subTest(output=output):
                self.assert_rejected_without_writes(output)

    def test_configured_archive_inside_vault_is_rejected_before_writes(self):
        self.configure(archive=self.vault / "04resources/mineru")
        self.assert_rejected_without_writes()

    def test_explicit_external_output_succeeds_with_vault_configured(self):
        self.configure()
        output = self.base / "external-staging/run"
        self.assertEqual(self.assert_success(output), output.resolve())

    def test_external_archive_default_succeeds_with_vault_configured(self):
        archive = self.base / "external-staging"
        self.configure(archive=archive)
        self.assertEqual(self.assert_success().parent, archive.resolve())

    def test_standalone_explicit_output_succeeds_without_vault_configuration(self):
        self.configure(vault=False)
        output = self.base / "standalone/run"
        self.assertEqual(self.assert_success(output), output.resolve())

    def test_standalone_archive_default_succeeds_without_vault_configuration(self):
        archive = self.base / "standalone"
        self.configure(vault=False, archive=archive)
        self.assertEqual(self.assert_success().parent, archive.resolve())


if __name__ == "__main__":
    unittest.main()
