"""Summarize compact records without running the genetic algorithm."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
import math
from pathlib import Path


def summarize(source, destination):
    profiles = defaultdict(list)
    identities = set()
    task_families = {}
    with gzip.open(source, "rt", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            identity = (str(row["profile"]), row["task"], row["seed"])
            if identity in identities:
                raise ValueError(f"Duplicate record: {identity}")
            identities.add(identity)
            if row["task"] in task_families and task_families[row["task"]] != row["family"]:
                raise ValueError("Conflicting family assignments for one instance")
            task_families[row["task"]] = row["family"]
            if not math.isfinite(row["final_gap_percent"]):
                raise ValueError("The optimality gap must be finite")
            profiles[str(row["profile"])].append(row)
    if not profiles:
        raise ValueError("No records to summarize")
    expected = None
    for rows in profiles.values():
        pairs = {(row["task"], row["seed"]) for row in rows}
        if expected is not None and pairs != expected:
            raise ValueError("The configurations use different instances or repetitions")
        expected = pairs
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(("profile", "runs", "families", "mean_gap_percent", "attained_95", "attained_99"))
        for profile, rows in sorted(profiles.items()):
            tasks = defaultdict(list)
            for row in rows:
                tasks[row["task"]].append(row["final_gap_percent"])
            families = defaultdict(list)
            for task, gaps in tasks.items():
                families[task_families[task]].append(math.fsum(gaps)/len(gaps))
            gap = math.fsum(math.fsum(xs)/len(xs) for xs in families.values())/len(families)
            attained = [sum(row["first_targets"][target] is not None for row in rows) for target in ("95", "99")]
            writer.writerow((profile, len(rows), len(families), gap, *attained))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Summarize previously recorded outcomes.")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    summarize(args.source, args.output)
