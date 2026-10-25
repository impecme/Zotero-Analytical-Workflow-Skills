from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
from urllib.parse import urlparse, unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from install_codex_skills import install
from check_retrieval_sync import REQUIRED


class InstallTests(unittest.TestCase):
    def test_standalone_retrieval_links_need_no_sibling_skills(self):
        with tempfile.TemporaryDirectory() as temp:
            standalone = Path(temp).resolve()
            for relative in REQUIRED:
                target = standalone / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / "skills/research-vault-literature-retrieval" / relative, target)
            for document in standalone.rglob("*.md"):
                for link in re.findall(r"\]\(([^)]+)\)", document.read_text(encoding="utf-8")):
                    parsed = urlparse(link)
                    if parsed.scheme or not parsed.path:
                        continue
                    target = (document.parent / unquote(parsed.path)).resolve()
                    self.assertTrue(target.is_relative_to(standalone), link)
                    self.assertTrue(target.exists(), link)

    def test_install_binds_resources_and_preserves_custom_analysis(self):
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "skills with spaces"
            targets = install(destination)
            self.assertEqual(len(targets), 7)
            writer = (destination / "zotero-analytical-writer/SKILL.md").read_text(encoding="utf-8")
            self.assertIn("教学示例，非论文实验数据", writer)
            self.assertIn(ROOT.as_posix(), writer)
            schema = (destination / "research-vault-knowledge-maintainer/references/knowledge-schema.md").read_text(encoding="utf-8")
            self.assertIn((ROOT / "templates").as_posix(), schema)
            self.assertFalse((destination / "config.toml").exists())

    def test_existing_customization_prevents_all_writes(self):
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp)
            custom = destination / "zotero-analytical-writer"
            custom.mkdir()
            (custom / "SKILL.md").write_text("personal customization", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                install(destination)
            self.assertEqual(list(destination.iterdir()), [custom])
            self.assertEqual((custom / "SKILL.md").read_text(), "personal customization")


if __name__ == "__main__":
    unittest.main()
