"""Run both public CLI examples and verify the new results against frozen references."""
import csv
import json
import subprocess
import sys
from pathlib import Path
from tempfile import mkdtemp

from processing.export import export_log
from processing.io import read_log
from tests.verifiers import parameters, tournament


ROOT = Path(__file__).resolve().parent
EXAMPLES = (
    ("parameters", "UC-s020", "fixed", "UC-s020-bank-97001-p00.json.gz", parameters),
    ("tournament", "UC-s040", "adaptive", "UC-s040-bank-110001-adaptive.json.gz", tournament),
)


def check_example(output, block, case, profile, reference, verifier):
    subprocess.run([sys.executable, "-X", "utf8", "-B", str(ROOT / "program/run.py"),
                    block, "--case", case, "--profile", profile, "--output", str(output)],
                   cwd=ROOT, check=True)
    journal = output / block / f"{case}-{profile}-q5000.json.gz"
    actual = read_log(journal)
    expected = read_log(ROOT / "tests/references" / block / reference)
    audit = verifier.verify_log(actual)
    if audit["verification_status"] != "VERIFIED" or audit["new_calls"] != 5000:
        raise ValueError(f"Replay failed: {case}/{profile}")
    actual.pop("timing_ns", None)
    expected.pop("timing_ns", None)
    if actual != expected:
        raise ValueError(f"Reference mismatch: {case}/{profile}")
    table, figure = export_log(journal, output / block)
    with table.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if (len(rows) != 5000 or int(rows[-1]["record_profit"]) != audit["record_profit"]
            or not figure.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")):
        raise ValueError(f"Export mismatch: {case}/{profile}")
    print(f"{case} {profile}: VERIFIED | 5000 | {audit['record_profit']}", flush=True)
    return {"case": case, "profile": profile, "reference": reference, "status": "VERIFIED",
            "new_calls": audit["new_calls"], "best_value": audit["record_profit"],
            "journal": journal.relative_to(output).as_posix()}


def main():
    results = ROOT / "results"
    results.mkdir(exist_ok=True)
    output = Path(mkdtemp(prefix="local_", dir=results))
    print(f"Results: {output}", flush=True)
    checks = [check_example(output, *example) for example in EXAMPLES]
    (output / "verification.json").write_text(
        json.dumps(checks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
