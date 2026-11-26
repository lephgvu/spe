"""Summarize saved runs and redraw the two factor studies."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics
import hashlib
import platform
import scipy

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import t as student_t
from spe_sim.theory import reference


def confidence(values):
    values = [value for value in values if value is not None]
    n = len(values)
    if not n:
        return None, None, None, 0
    mean = statistics.mean(values)
    if n == 1:
        return mean, None, None, 1
    half = float(student_t.ppf(.975, n-1)) * statistics.stdev(values) / math.sqrt(n)
    return mean, mean-half, mean+half, n


def write_csv(path, rows):
    if not rows:
        return
    with Path(path).open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def load_runs(paths):
    configs, groups, hashes = {}, {}, None
    for path in paths:
        directory = Path(path)
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        if hashes is not None and hashes != manifest["source_sha256"]:
            raise ValueError("Do not combine runs from different simulation source versions")
        hashes = manifest["source_sha256"]
        for c in manifest["configs"]:
            if c["id"] in configs:
                raise ValueError("Repeated config id across input directories")
            configs[c["id"]] = c
            groups[c["id"]] = []
        for line in (directory / "runs.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["status"] != "COMPLETED":
                raise ValueError("Input contains a FAILED run: " + row["config_id"])
            groups[row["config_id"]].append(row)
    for name, runs in groups.items():
        c = configs[name]
        if len(runs) != c["replications"]:
            raise ValueError("Incomplete replication set: " + name)
        expected = {(i, c["base_seed"]+i) for i in range(c["replications"])}
        if {(r["replication"], r["seed"]) for r in runs} != expected:
            raise ValueError("Duplicate or unexpected replication / seed: " + name)
    return configs, groups


def summarize(configs, groups):
    summary, stations, counts = [], [], []
    for name, runs in groups.items():
        c = configs[name]
        theory = reference(c) if c["kind"] == "single" else {}
        metrics = ["R", "P_drop", "U_max", "X"]
        if c["kind"] == "single":
            metrics += ["L", "Lq", "W"]
        for metric in metrics:
            values = [r["metrics"][metric] if metric in r["metrics"]
                      else r["metrics"]["stations"]["Queue"][metric] for r in runs]
            mean, low, high, n = confidence(values)
            ref = theory.get(metric)
            error = abs(mean-ref) if mean is not None and ref is not None else None
            summary.append(dict(config=name, metric=metric, mean=mean, CI_low=low, CI_high=high,
                replications_used=n, theory=ref, abs_error=error,
                relative_error_percent=100*error/abs(ref) if error is not None and ref != 0 else None,
                theory_inside_CI=low <= ref <= high if ref is not None and low is not None else None))
        count = dict(config=name)
        for key in ("N", "completed", "dropped", "unfinished"):
            count[key+"_mean"] = statistics.mean(r["metrics"][key] for r in runs)
            count[key+"_sum"] = sum(r["metrics"][key] for r in runs)
        counts.append(count)
        for node in c["resources"]:
            for metric in ("U", "L", "Lq", "X", "P_b", "W", "R"):
                mean, low, high, n = confidence([r["metrics"]["stations"][node][metric] for r in runs])
                stations.append(dict(config=name, node=node, metric=metric, mean=mean,
                    CI_low=low, CI_high=high, replications_used=n))
    return summary, stations, counts


def plot_factor(rows, factor, output):
    plt.rcParams.update({"font.size": 12})
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.5))
    for ax, metric, scale, label in zip(axes, ("R", "P_drop", "U_max"), (1, 100, 100),
            ("Mean response time (s)", "Request loss (%)", "Maximum utilization (%)")):
        x = [row[factor] for row in rows]
        y = [row[metric+"_mean"]*scale for row in rows]
        errors = [(row[metric+"_high"]-row[metric+"_mean"])*scale for row in rows]
        ax.errorbar(x, y, yerr=errors, fmt="o-", capsize=4, linewidth=1.6, color="#245979")
        ax.set_xlabel("Arrival rate alpha (requests/s)" if factor == "alpha" else "Feedback probability p")
        ax.set_ylabel(label); ax.set_xticks(x); ax.grid(alpha=.2); ax.set_ylim(bottom=0)
    fig.suptitle("Mean and 95% CI across independent replications")
    fig.tight_layout(); fig.savefig(output, dpi=180); plt.close(fig)


def factor_data(configs, summary, factor):
    index = {(r["config"], r["metric"]): r for r in summary}
    networks = {n:c for n,c in configs.items() if c["kind"] == "network"}
    if not networks:
        return []
    if "BASE" not in networks:
        raise ValueError("Factor studies require a BASE network configuration")
    baseline = networks["BASE"]
    controlled = ("p", "resources", "t0", "t1", "tend") if factor == "alpha" else ("alpha", "resources", "t0", "t1", "tend")
    rows, seen = [], set()
    for name, c in networks.items():
        if any(c[key] != baseline[key] for key in controlled):
            continue
        if c[factor] in seen:
            raise ValueError("Repeated factor value in " + factor + " study")
        seen.add(c[factor])
        row = dict(config=name)
        row[factor] = c[factor]
        for metric in ("R", "P_drop", "U_max"):
            r = index[(name, metric)]
            if r["CI_low"] is None:
                raise ValueError("Factor plots require at least two replications per point")
            row.update({metric+"_mean":r["mean"], metric+"_low":r["CI_low"], metric+"_high":r["CI_high"]})
        rows.append(row)
    return sorted(rows, key=lambda row: row[factor])


def plot_pilot(configs, groups, out):
    summary, trajectory = [], []
    fig, axes = plt.subplots(len(configs), 2, figsize=(11, 3*len(configs)), squeeze=False)
    for i, (name, c) in enumerate(configs.items()):
        runs = groups[name]
        summary.append(dict(config=name, replications=len(runs),
            R=confidence([r["metrics"]["R"] for r in runs])[0],
            P_drop=confidence([r["metrics"]["P_drop"] for r in runs])[0],
            unfinished=sum(r["metrics"]["unfinished"] for r in runs)))
        points = {}
        for r in runs:
            for b in r["metrics"].get("trajectory", []):
                points.setdefault((b["node"], b["t"]), []).append(b)
        if not points:
            raise ValueError("Pilot plot needs runs generated with bin_width")
        for node, spec in c["resources"].items():
            line = []
            for (point_node, t), values in sorted(points.items()):
                if point_node != node: continue
                row = dict(config=name, node=node, t=t,
                    busy=statistics.mean(v["busy"] for v in values),
                    Lq=statistics.mean(v["Lq"] for v in values))
                trajectory.append(row); line.append(row)
            scale = spec["c"] or 1
            axes[i, 0].plot([r["t"] for r in line], [r["busy"]/scale for r in line], label=node, linewidth=1)
            axes[i, 1].plot([r["t"] for r in line], [r["Lq"] for r in line], label=node, linewidth=1)
        for ax in axes[i]:
            ax.axvline(c["t0"], color="black", linestyle="--", linewidth=1)
            ax.set_title(name); ax.set_xlabel("Simulation time (s)"); ax.grid(alpha=.2)
        axes[i, 0].set_ylabel("Utilization (finite servers)")
        axes[i, 1].set_ylabel("Mean queue length")
    axes[0, 0].legend(loc="best")
    fig.tight_layout(); fig.savefig(out/"pilot.png", dpi=140); plt.close(fig)
    write_csv(out/"pilot_summary.csv", summary)
    write_csv(out/"pilot_trajectory.csv", trajectory)


def main():
    parser = argparse.ArgumentParser(description="Summarize saved simulation batches")
    parser.add_argument("--input", action="append", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--pilot", action="store_true", help="Plot state trajectories instead of factor studies")
    args = parser.parse_args()
    configs, groups = load_runs(args.input)
    out = Path(args.output); out.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    analysis_paths = [Path(__file__).resolve(), root / "src/spe_sim/theory.py"]
    provenance = dict(
        python=platform.python_version(), scipy=scipy.__version__,
        matplotlib=matplotlib.__version__, inputs=args.input,
        analysis_sha256={p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in analysis_paths},
        input_manifest_sha256={str(path): hashlib.sha256((Path(path)/"manifest.json").read_bytes()).hexdigest()
                               for path in args.input})
    (out / "analysis_manifest.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    if args.pilot:
        plot_pilot(configs, groups, out)
        print("Saved separate pilot trajectories")
        return
    summary, stations, counts = summarize(configs, groups)
    write_csv(out / "summary.csv", summary)
    write_csv(out / "stations.csv", stations)
    write_csv(out / "counts.csv", counts)
    for factor in ("alpha", "p"):
        rows = factor_data(configs, summary, factor)
        if rows:
            write_csv(out / (factor+".csv"), rows)
            plot_factor(rows, factor, out / (factor+".png"))
    print(f"Analyzed {sum(map(len, groups.values()))} runs in {len(groups)} configurations")


if __name__ == "__main__": main()
