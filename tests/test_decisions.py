"""Keep architecture references consistent as records are added."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "docs/decisions"


class DecisionTests(unittest.TestCase):
    """Verify public records with no driver, network or Git dependency."""

    def test_index(self):
        """Every numbered decision has one index row and the same status."""
        index = (FOLDER / "README.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| \[(\d{4})\]\(([^)]+)\) \| [^|]+ \| ([^|]+?) \|", index, re.M)
        self.assertTrue(rows)
        # Check duplicates separately because converting the index to a set would hide them.
        self.assertEqual(len(rows), len({number for number, _, _ in rows}))
        self.assertEqual({file for _, file, _ in rows}, {p.name for p in FOLDER.glob("[0-9]*.md")})
        for number, file, status in rows:
            with self.subTest(file=file):
                self.assertTrue(file.startswith(number + "-"))
                self.assertIn(status, {"Proposed", "Accepted", "Rejected", "Superseded"})
                body = (FOLDER / file).read_text(encoding="utf-8")
                self.assertIn(f"| Status | {status} |", body)

    def test_local_references(self):
        """Resolve record links and check that numbered comments have targets."""
        # A code comment can reference a decision by number without duplicating its filename.
        ids = {p.name[:4] for p in FOLDER.glob("[0-9]*.md")}
        for path in FOLDER.glob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if link.startswith(("https://", "http://", "#")):
                    continue
                # A fragment names a section inside the linked file.
                target = (path.parent / link.partition("#")[0]).resolve()
                self.assertTrue(target.is_relative_to(ROOT) and target.is_file(), (path.name, link))
        for folder in ("thermalwatch", "prototype/live"):
            for path in (ROOT / folder).rglob("*"):
                if path.suffix in {".py", ".sql", ".js"}:
                    for number in re.findall(r"ADR (\d{4})", path.read_text(encoding="utf-8")):
                        self.assertIn(number, ids, path.name)
