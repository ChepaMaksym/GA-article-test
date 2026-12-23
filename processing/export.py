"""Export a saved log to CSV and a best-value plot outside the search core."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def export_log(source, destination):
    """Create a table and plot from a saved log without running a search.

    source: path to an existing .json.gz log.
    destination: directory for candidates.csv and record.png, not a file name.
    Return both output paths; existing files are never overwritten.
    """
    source, destination = Path(source), Path(destination)
    with gzip.open(source, "rt", encoding="utf-8") as stream:
        log = json.load(stream)
    csv_path = destination / "candidates.csv"
    image_path = destination / "record.png"
    for path in (csv_path, image_path):
        if path.exists():
            raise FileExistsError(path)
    destination.mkdir(parents=True, exist_ok=True)
    with csv_path.open("x", encoding="utf-8-sig", newline="") as stream:
        # call: new evaluation; generation: generation number; weight/profit: totals.
        # feasible: capacity is respected; duplicate: this mask was evaluated before.
        # record_profit: best value; record_call: evaluation that first achieved it.
        columns = ("call", "generation", "weight", "profit", "feasible", "duplicate", "record_profit", "record_call")
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(log["candidates"])
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4.5), constrained_layout=True)
    initial_record = max((score["profit"] for score in log["initial_scores"] if score["feasible"]), default=None)
    queries = [0] + [c["call"] for c in log["candidates"]]
    records = [initial_record] + [c["record_profit"] for c in log["candidates"]]
    ax.step(queries, records, where="post")
    ax.set_xlabel("Objective evaluations after initialization")
    ax.set_ylabel("Best feasible value")
    ax.grid(alpha=.25)
    fig.savefig(image_path, dpi=180)
    plt.close(fig)
    return csv_path, image_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export a stored log as a table and a plot.")
    parser.add_argument("journal", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    for path in export_log(args.journal, args.output):
        print(path)
