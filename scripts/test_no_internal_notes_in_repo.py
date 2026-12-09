"""Check tracked text files for private paths and internal notes."""

import os
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]
CHECK_PATH = "scripts/test_no_internal_notes_in_repo.py"
PATTERN = re.compile(
    rb"/Users/matthewkerr"
    rb"|~/ops"
    rb"|launch/ORG"
    rb"|RULES [0-9]+"
    rb"|MATTHEW-SAID"
    rb"|codex/jobs"
    rb"|cx-20[0-9]{6}"
    rb"|CEO-OPEN"
    rb"|X-Actor"
    rb"|\bCEO\b"
    rb"|Article Studio"
    rb"|Conversion Desk"
    rb"|Growth Guard"
    rb"|Merge Desk"
    rb"|Quality Desk"
)


def test_no_internal_notes_in_repo():
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    hits = []
    for filename in os.fsdecode(tracked).split("\0"):
        if not filename or filename == CHECK_PATH or filename.startswith(".github/"):
            continue
        path = ROOT / filename
        if path.is_symlink() or not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data:
            continue
        for number, line in enumerate(data.split(b"\n"), 1):
            if PATTERN.search(line):
                hits.append(f"{filename}:{number}")

    assert not hits, "Internal references found:\n" + "\n".join(hits)
