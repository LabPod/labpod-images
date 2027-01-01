import re
import subprocess
import unittest
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parent.parent
PRIVATE_REFERENCE = re.compile(
    r"\bpkgpl" r"/"
    r"|\blabpod/labpod/(?:issues|pull)/\d+\b"
    r"|(?:\blabpod|(?<![\w/#]))#\d+\b"
    r"|\b(?:issue|ticket|pr)\s+(?:#\s*)?\d+\b"
    r"|\b(?:hpc[-_]?\d+|gpu[-_]?(?:server|node)[-_]?\d+|gpu[-_]?\d{2,})\b"
    r"|\b[a-z0-9-]+\.(?:internal|lan|local)\b"
    r"|/(?:work|home)/[^/\s]+/(?:\.(?:codex|agents)|(?-i:[A-Z][\w.-]*))(?:/|\b)",
    re.IGNORECASE,
)


LABPOD_NAME = re.compile(r"(?<![\w.-])labpod-[a-z0-9_.-]+", re.IGNORECASE)
PUBLIC_REPOSITORIES = {"labpod-connect", "labpod-cookbook", "labpod-images"}

# These spellings are used for local commands, test output and image tags.
LOCAL_REFERENCES = {
    "labpod-buildx-smoke-ok",
    "labpod-bump-pins",
    "labpod-code-server",
    "labpod-pr19-smoke",
    "labpod-rstudio",
    "/usr/local/bin/labpod-rstudio",
    "/tmp/labpod-smoke-",
    "${XDG_RUNTIME_DIR:-/tmp}/labpod-rstudio-",
    "/work/labpod-demo",
}


def has_private_reference(text):
    text = unquote(text).replace("\\/", "/").replace("\\", "/")
    if PRIVATE_REFERENCE.search(text):
        return True
    for match in LABPOD_NAME.finditer(text):
        token = match.group().lower().rstrip(".")
        if token.removesuffix(".git") in PUBLIC_REPOSITORIES:
            continue
        prefix = re.search(r"""(?:^|[\s"'`=])([^\s"'`=]*)$""", text[:match.start()])
        suffix = text[match.end():]
        if prefix and prefix[1] + token in LOCAL_REFERENCES and not suffix.startswith(("/", "#")):
            continue
        return True
    return False


class PublicReferencesTest(unittest.TestCase):
    def test_tracked_files_have_no_private_references(self):
        paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        violations = []
        for name in filter(None, paths.decode().split("\0")):
            if has_private_reference(name):
                violations.append("tracked filename contains a private reference")
                continue
            path = ROOT / name
            contents = (
                str(path.readlink())
                if path.is_symlink()
                else path.read_text(encoding="utf-8", errors="replace")
            )
            for number, line in enumerate(contents.splitlines(), start=1):
                if has_private_reference(line):
                    violations.append(f"{name}:{number}")
        self.assertEqual(
            violations, [], "Remove private references or cite public sources."
        )

    def test_pattern_detects_private_references(self):
        # Assembled from parts so this file does not flag itself.
        private = [
            "pkgpl" + "/labpod#" + "12",
            "fixes #" + "12",
            "iss" + "ue 12",
            "hpc" + "01",
            "node.inter" + "nal",
            "/work/alice/" + "ExampleCheckout/tools",
        ]
        for text in private:
            with self.subTest(text=text):
                self.assertTrue(has_private_reference(text), text)
        public = "https://github.com/huggingface/transformers/issues/49380"
        self.assertFalse(has_private_reference(public), public)

    def test_unlisted_repository_names_are_rejected(self):
        synthetic = "labpod-" + "example-private"
        references = [
            synthetic,
            f"https://github.com/LabPod/{synthetic}.tools",
            "https://github.com/LabPod/labpod%" + "2Dexample-private",
            "git@github.com:LabPod/" + "labpod-" + "rstudio.git",
            "https://github.com/%70" + "kgpl%2Flabpod-images",
        ]
        for reference in references:
            with self.subTest(reference=reference):
                self.assertTrue(has_private_reference(reference), reference)

    def test_repository_names_do_not_block_public_links_or_local_identifiers(self):
        references = [
            "https://github.com/LabPod/LabPod-Images.git",
            "LabPod/labpod-connect",
            "LabPod/labpod-cookbook",
            "https://github.com/LabPod/labpod/releases",
            "Run labpod-rstudio for the smoke test.",
            "/usr/local/bin/labpod-rstudio",
            "/work/comfyui/custom_nodes",
        ]
        for reference in references:
            with self.subTest(reference=reference):
                self.assertFalse(has_private_reference(reference), reference)
