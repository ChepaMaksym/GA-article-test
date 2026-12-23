"""Recompute the paired comparisons from compact, verified run endpoints."""

import csv
from fractions import Fraction
import gzip
from hashlib import sha256
import json
from math import ceil, floor, isclose
from pathlib import Path
from statistics import NormalDist, mean

import numpy as np


HERE = Path(__file__).resolve().parent
BASES = (90, 100)
METRICS = ("gap", "t93")
CONTROLS = ("k2", "k3", "tuned_static", "donor_schedule", "same_mechanism_H145")
TOTAL = 100_000
HISTORICAL = '[90,"fixed",30,2,1,145,null]'


def endpoint(record, metric):
    if metric == "gap":
        return Fraction(100 * (record["optimum"] - record["best"]), record["optimum"])
    hit = record["hits"]["93"]
    return Fraction(TOTAL if hit is None else hit)


# The registered resampling and pairing procedures from the independent experiment.
# See the archived analysis.py and confirmatory.py linked from the project README.
def bca(differences, seed=196031):
    """Resample paired cluster effects (ten families or thirty manifests)."""
    d=np.asarray(differences,dtype=float)
    if d.shape not in ((10,),(30,)) or not np.isfinite(d).all():
        raise ValueError("Incomplete paired cluster effects")
    effect=float(d.mean())
    loo=(d.sum()-d)/(len(d)-1)
    result=dict(effect=effect,leave_one_out=loo.tolist(),confidence=.9975)
    if np.all(d==d[0]):
        return dict(result,status="DEGENERATE",interval=None)
    rng=np.random.default_rng(seed)
    samples=np.sort(d[rng.integers(len(d),size=(50000,len(d)))].mean(axis=1))
    prob=(sum(samples<effect)+.5*sum(samples==effect))/len(samples)
    if not 0<prob<1:
        return dict(result,status="DEGENERATE",interval=None)
    normal=NormalDist()
    z0=normal.inv_cdf(prob)
    centered=loo.mean()-loo
    acceleration=np.sum(centered**3)/(6*np.sum(centered**2)**1.5)
    limits=[]
    for q in (.00125,.99875):
        z=z0+normal.inv_cdf(q)
        denominator=1-acceleration*z
        if denominator<=0:
            return dict(result,status="DEGENERATE",interval=None)
        index=(len(samples)-1)*normal.cdf(z0+z/denominator)
        low,high=floor(index),ceil(index)
        limits.append(float(samples[low]+(index-low)*(samples[high]-samples[low])))
    return dict(result,status="ESTIMATED" if limits[0]<limits[1] else "DEGENERATE",interval=limits)


def compare(rows, roles, clusters, seeds, *, parcels=False):
    expected_roles = {(pc, metric, role) for pc in BASES for metric in METRICS
                      for role in ("candidate", *CONTROLS)}
    if set(roles) != expected_roles:
        raise ValueError("Incomplete frozen role mapping")
    if any(value is None and role != "same_mechanism_H145"
           for (_, _, role), value in roles.items()):
        raise ValueError("Unexpected inapplicable comparison")
    seeds = tuple(seeds)
    if len(set(seeds)) != 10 or len(seeds) != 10:
        raise ValueError("Expected ten distinct paired seeds")
    if len(clusters) != (30 if parcels else 10):
        raise ValueError("Invalid number of independent units")
    tasks = [task for members in clusters.values() for task in members]
    if len(tasks) != 30 or len(set(tasks)) != 30 or any(
            len(members) != (1 if parcels else 3) for members in clusters.values()):
        raise ValueError("Invalid independent-unit membership")
    physical = set(roles.values()) - {None}
    expected = {(task, seed, cfg) for task in tasks for seed in seeds for cfg in physical}
    indexed = {}
    optima = {}
    for row in rows:
        key = (row["task"], row["seed"], row["configuration"])
        if key not in expected or row["verified"] is not True or row["total"] != TOTAL:
            raise ValueError("Unexpected, duplicate or unverified physical case")
        expected.remove(key)
        opt = row["optimum"]
        if opt != optima.setdefault(row["task"], opt) or not 0 <= row["best"] <= opt or opt <= 0:
            raise ValueError("Inconsistent optimum or final score")
        hits = row["hits"]
        previous = 0
        for goal in (93,95,99):
            hit = hits[str(goal)]
            if (hit is not None) != (100*row["best"] >= goal*opt):
                raise ValueError("Threshold and record disagree")
            q = TOTAL+1 if hit is None else hit
            if type(q) is not int or not 1 <= q <= TOTAL+(hit is None) or q < previous:
                raise ValueError("Invalid first attainment")
            previous = q
        indexed[key] = row
    if expected:
        raise ValueError("Missing paired cases")
    results = []
    for pc in BASES:
        for metric in METRICS:
            candidate = roles[pc, metric, "candidate"]
            for role in CONTROLS:
                control = roles[pc, metric, role]
                result = dict(base=pc, metric=metric, control_role=role, candidate=candidate,
                              control=control, confidence=.9975)
                if control is None or control == candidate:
                    result.update(status="NOT_APPLICABLE" if control is None else "IDENTICAL")
                else:
                    effects = {}
                    for cluster in sorted(clusters):
                        differences = [mean(endpoint(indexed[task,seed,control],metric) -
                                            endpoint(indexed[task,seed,candidate],metric)
                                            for seed in seeds) for task in clusters[cluster]]
                        effects[cluster] = float(mean(differences))
                    stats = bca(list(effects.values()))
                    interval = stats["interval"]
                    result.update(stats, cluster_effects=effects,
                                  supported=bool(stats["status"]=="ESTIMATED" and interval[0]>0))
                    for name, cfg in (("candidate",candidate),("control",control)):
                        subset = [indexed[t,s,cfg] for t in tasks for s in seeds]
                        result[name+"_mean"] = float(mean(endpoint(r,metric) for r in subset))
                        result[name+"_misses93"] = sum(r["hits"]["93"] is None for r in subset)
                results.append(result)
    return results


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def read_csv(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def load_roles():
    data = (HERE / "roles.json").read_bytes()
    require(sha256(data).hexdigest() == "7321d3f29568967ffac1be9180d6a506a3de2b41bd48eb913cb6b91adae8b826",
            "The registered set of roles has changed")
    roles = {}
    for entry in json.loads(data)["roles"]:
        for name, cfg in dict(candidate=entry["candidate"], **entry["controls"]).items():
            roles[entry["pc"], entry["metric"], name] = json.dumps(cfg, separators=(",", ":"))
    return roles


def verify():
    roles = load_roles()
    source = (HERE / "outcomes.csv.gz").read_bytes()
    require(sha256(source).hexdigest() == "521b22702498f7532bf21b4d395bfd8ce1fe7a6750744a9ac3dff673d77cd1c3",
            "The compact outcome file has changed")
    records = {"kplib": [], "parcels": []}
    optima = {row["instance"]: int(row["optimum"]) for row in read_csv("kplib.csv")}
    require(len(optima) == 30, "Expected 30 KPLIB instances")
    historical = set()
    for r in csv.DictReader(gzip.decompress(source).decode("utf-8").splitlines()):
        task = r["task"]
        # The digest binds this extract to the previously verified 100,000-evaluation runs.
        run = dict(task=task, seed=int(r["seed"]), configuration=r["configuration"],
                   verified=r["verified"] == "1", total=int(r["total"]),
                   optimum=int(r["optimum"]), best=int(r["best"]),
                   hits={g: int(r["hit" + g]) if r["hit" + g] else None for g in ("93", "95", "99")})
        if r["dataset"] == "kplib":
            require(optima[task] == run["optimum"], "KPLIB reference value differs")
        if run["configuration"] == HISTORICAL:
            require(r["dataset"] == "parcels" and (task, run["seed"]) not in historical,
                    "Unexpected historical control")
            historical.add((task, run["seed"]))
            continue
        records[r["dataset"]].append(run)
    expected = read_csv("comparisons.csv")
    require(len(expected) == 40, "Expected 40 registered comparison slots")
    table = {(r["dataset"], int(r["crossover_pct"]), r["metric"], r["control_role"]): r
             for r in expected}
    trips = {f"trip-{i:02}" for i in range(7, 37)}
    require(historical == {(t, s) for t in trips for s in range(197001, 197011)},
            "Incomplete descriptive controls")
    for data, rows in records.items():
        parcels = data == "parcels"
        if parcels:
            clusters = {t: [t] for t in trips}
            seeds = range(197001, 197011)
        else:
            clusters = {f"s{i:03}": [f"n00100-{k}-s{i:03}" for k in ("UC", "WC", "SC")]
                        for i in range(80, 90)}
            seeds = range(196001, 196011)
        computed = compare(rows, roles, clusters, seeds, parcels=parcels)
        for r in computed:
            key = data, r["base"], r["metric"], r["control_role"]
            stored = table.pop(key)
            for field in ("candidate", "control", "status"):
                require(stored[field] == r[field], (key, field))
            require(float(stored["confidence"]) == r["confidence"], key)
            if r["status"] == "IDENTICAL":
                require(all(not stored[f] for f in ("ci_low", "ci_high", "difference",
                                                    "candidate_mean", "control_mean")), key)
                continue
            for field, value in (("ci_low", r["interval"][0]), ("ci_high", r["interval"][1]),
                                 ("difference", r["effect"]), ("candidate_mean", r["candidate_mean"]),
                                 ("control_mean", r["control_mean"])):
                require(isclose(float(stored[field]), value, rel_tol=1e-10, abs_tol=1e-10), (key, field))
        print(f"{data}: {len(rows)} paired outcomes, {len(computed)} comparison slots verified")
    require(not table, "Unexpected comparison")
    print("All 40 comparison slots checked, including two identical configurations.")


if __name__ == "__main__":
    verify()
