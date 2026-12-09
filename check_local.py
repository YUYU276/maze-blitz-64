"""Local check for the maze solver against the kit's public examples.

Runs main.py through the same file contract the grader uses, with the
input mounted in a temp directory, and compares each answer with the
reference output. Usage: python3 check_local.py <kit-dir>
"""

import subprocess
import sys
import tempfile
import time
from pathlib import Path


def check_one(kit, case_id):
    src = kit / "examples" / "input" / (case_id + ".in")
    want = kit / "examples" / "reference" / (case_id + ".out")
    with tempfile.TemporaryDirectory() as tmp:
        ind = Path(tmp) / "in"
        outd = Path(tmp) / "out"
        ind.mkdir()
        outd.mkdir()
        (ind / (case_id + ".in")).write_bytes(src.read_bytes())
        started = time.perf_counter()
        # Drive the program through a tiny driver so the file contract
        # is exercised with the temp directories.
        code = (
            "import sys; sys.path.insert(0, '.');"
            "from main import run;"
            f"run({str(ind)!r}, {str(outd)!r})"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=Path(__file__).parent,
            capture_output=True,
        )
        elapsed = time.perf_counter() - started
        if proc.returncode != 0:
            return case_id, False, f"exit {proc.returncode}: {proc.stderr.decode()[:300]}", elapsed
        got = (outd / (case_id + ".out")).read_bytes()
        if got == want.read_bytes():
            return case_id, True, "match", elapsed
        return case_id, False, f"got {got[:80]!r} want {want.read_bytes()[:80]!r}", elapsed


def main():
    kit = Path(sys.argv[1])
    ok = True
    for case_id in ("ex1-brief", "ex2-edges", "p1-practice"):
        name, passed, note, secs = check_one(kit, case_id)
        print(f"{name}: {'PASS' if passed else FAIL} ({note}) in {secs:.3f}s")
        ok = ok and passed
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
