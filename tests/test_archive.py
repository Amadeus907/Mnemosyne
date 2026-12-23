import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "amadeus-project-archivist/scripts"))
import archive as a


class Snapshot(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "lab"
        self.root.mkdir()
        self.target = self.root.parent / "snapshot.zip"
        self.file = self.root / "实验.txt"
        self.file.write_bytes(b"data")

    def pack(self, *paths):
        return a.pack(self.root, self.target, paths or [self.file.name])

    def test_portable(self):
        rows = self.pack()
        self.assertEqual(set(rows[0]), {"path", "size", "sha256"})
        restored = self.root.parent / "copy"
        with zipfile.ZipFile(self.target) as z:
            z.extractall(restored)
        self.assertEqual(a.check(self.target, restored), rows)
        (restored / self.file.name).write_bytes(b"edit")
        with self.assertRaises(ValueError):
            a.check(self.target, restored)

    def test_no_overwrite(self):
        self.pack()
        with self.assertRaises(FileExistsError):
            self.pack()

    def test_bad_names(self):
        for name in ["../private", "C:/x", "/etc/passwd", ".env", "NUL", "MANIFEST.json"]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.pack(name)
        self.assertFalse(self.target.exists())

    def test_repeated_member(self):
        with self.assertRaises(ValueError):
            self.pack(self.file.name, self.file.name)

    def test_inside_project(self):
        with self.assertRaises(ValueError):
            a.pack(self.root, self.root / "out.zip", [self.file.name])

    def test_content_mismatch(self):
        with zipfile.ZipFile(self.target, "x") as z:
            z.writestr("a", b"bad")
            z.writestr(a.INDEX, json.dumps([dict(path="a", size=3, sha256="0"*64)]))
        with self.assertRaisesRegex(ValueError, "Content mismatch"):
            a.check(self.target)

    def test_extra_entry(self):
        self.pack()
        with zipfile.ZipFile(self.target, "a") as z:
            z.writestr("extra", "unexpected")
        with self.assertRaises(ValueError):
            a.check(self.target)

    def test_scan(self):
        (self.root / ".env").write_bytes(b"data")
        (self.root / "private").mkdir()
        (self.root / "private" / "a").write_bytes(b"data")
        (self.root / "copy").write_bytes(b"data")
        report = a.scan(self.root, True, ["private"])
        self.assertEqual(report["skipped"], [".env", "private"])
        self.assertEqual(report["duplicates"][0]["file_ids"], 2)
        self.assertEqual(report["logical_bytes"], 8)

    def test_hard_link(self):
        os.link(self.file, self.root / "alias")
        self.assertEqual(a.scan(self.root, True)["duplicates"][0]["file_ids"], 1)

    def test_reparse_flag(self):
        from unittest.mock import Mock
        entry = Mock()
        entry.lstat.return_value = Mock(st_mode=0o100644, st_file_attributes=1024)
        with self.assertRaises(ValueError):
            a.inspect(entry)

    def test_symlink(self):
        try:
            (self.root / "link").symlink_to(self.file)
        except OSError:
            self.skipTest("Symbolic links unavailable")
        self.assertIn("link", a.scan(self.root)["skipped"])
        with self.assertRaises(ValueError):
            self.pack("link")



    def test_report(self):
        from report import render, category
        data = a.scan(self.root)
        data["files"][0]["path"] = "<script>alert(1)</script>"
        page = render(data)
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertEqual(category("simulation.MPH"), "Simulation")
        self.assertEqual(category("checkpoint.pt"), "Model")

    def test_report_cli(self):
        import subprocess
        out = self.root.parent / "audit.html"
        cmd = [sys.executable, a.__file__, "scan", str(self.root), "--html"]
        subprocess.run(cmd + [str(out)], check=True, capture_output=True)
        for path in [out, self.root / "internal.html"]:
            self.assertNotEqual(subprocess.run(cmd + [str(path)], capture_output=True).returncode, 0)
        self.assertFalse((self.root / "internal.html").exists())

    def test_documentation_encoding(self):
        root = Path(__file__).resolve().parents[1]
        for name in ("README.md", "CHANGELOG.md", "amadeus-project-archivist/SKILL.md"):
            with self.subTest(document=name):
                text = (root / name).read_text(encoding="utf-8")
                self.assertNotIn("\ufffd", text)
