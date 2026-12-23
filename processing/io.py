"""Keep file handling and input identity separate from the search core."""
from pathlib import Path
import gzip
import hashlib
import json

ROOT = Path(__file__).resolve().parent.parent


def load_case(block, case_id, data_dir=None):
    """Load one frozen initial population and verify its checksum.

    block: comparison to run, either parameters or tournament.
    case_id: an allowed instance name for this block, such as UC-s020.
    data_dir: directory containing manifest.json and inputs; None uses the
        package's data directory.
    Return the problem, initial population, and random generator inputs;
    the tournament block also includes a frozen donor schedule.
    """
    if (block, case_id) not in {("parameters", "UC-s020"), ("parameters", "SC-s020"),
                                ("tournament", "UC-s040"), ("tournament", "SC-s040")}:
        raise ValueError("Unknown instance for this comparison")
    root = Path(data_dir) if data_dir is not None else ROOT / "data"
    path = root / block / f"{case_id}.json"
    data = path.read_bytes()
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    matches = [row for row in manifest["cases"] if row["block"] == block and row["case"] == case_id]
    if len(matches) != 1 or hashlib.sha256(data).hexdigest() != matches[0]["sha256"]:
        raise ValueError("Initial data checksum mismatch")
    case = json.loads(data)
    if case["case"] != case_id or case["block"] != block:
        raise ValueError("Initial case identifiers do not match")
    return case


def write_log(path, log):
    """Write a complete log without overwriting existing results.

    path: new output file, normally with a .json.gz suffix.
    log: dictionary returned by run_ga; compression preserves its numeric data.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(log, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    with path.open("xb") as stream:
        stream.write(gzip.compress(raw, mtime=0))
    return path


def read_log(path):
    """Read a log dictionary from an existing compressed .json.gz file."""
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)
