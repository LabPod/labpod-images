import re
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PRIVATE_REFERENCE = re.compile(
    r"\bpkgpl(?:[/\\]|%2f)"
    r"|\blabpod[/\\]labpod-(?:connect-src|license)\b"
    r"|\blabpod/labpod/(?:issues|pull)/\d+\b"
    r"|(?:\blabpod|(?<![\w/#]))#\d+\b"
    r"|\b(?:issue|ticket|pr)\s+(?:#\s*)?\d+\b"
    r"|\b(?:hpc[-_]?\d+|gpu[-_]?(?:server|node)[-_]?\d+|gpu[-_]?\d{2,})\b"
    r"|\b[a-z0-9-]+\.(?:internal|lan|local)\b"
    r"|/(?:work|home)/[^/\s]+/(?:DQue|\.codex|\.agents)(?:/|\b)",
    re.IGNORECASE,
)


class PublicReferencesTest(unittest.TestCase):
    def test_tracked_files_have_no_private_references(self):
        paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        violations = []
        for name in filter(None, paths.decode().split("\0")):
            if PRIVATE_REFERENCE.search(name):
                violations.append("tracked filename contains a private reference")
                continue
            path = ROOT / name
            contents = (
                str(path.readlink())
                if path.is_symlink()
                else path.read_text(encoding="utf-8", errors="replace")
            )
            for number, line in enumerate(contents.splitlines(), start=1):
                if PRIVATE_REFERENCE.search(line):
                    violations.append(f"{name}:{number}")
        self.assertEqual(
            violations, [], "Use a public URL when citing an upstream issue."
        )
