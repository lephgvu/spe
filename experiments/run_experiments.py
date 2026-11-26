"""Run a configuration file; save one record per independent replication."""
import argparse
import copy
import hashlib
import json
import logging
import math
from pathlib import Path
import platform
from dataclasses import asdict

from spe_sim.metrics import MetricsCollector
from spe_sim.network import build_network, make_streams, StationConfig
from spe_sim.queue_node import QueueNodeLP
from spe_sim.single_queue import SingleQueue


def load_configs(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if "cases" not in data:
        configs = [data]
    else:
        configs = []
        for case in data["cases"]:
            c = copy.deepcopy(data["defaults"])
            c.update(case)
            configs.append(c)
    names = set()
    for c in configs:
        validate(c)
        if c["id"] in names:
            raise ValueError("Duplicate config id")
        names.add(c["id"])
    return configs


def validate(c):
    if c.get("kind") not in ("network", "single"):
        raise ValueError("kind must be network or single")
    if not isinstance(c.get("id"), str) or not c["id"]:
        raise ValueError("Config needs an id")
    for key in ("alpha", "t0", "t1", "tend"):
        if not isinstance(c[key], (int, float)) or not math.isfinite(c[key]):
            raise ValueError("Invalid " + key)
    if c["alpha"] < 0 or not 0 <= c["t0"] < c["t1"] <= c["tend"]:
        raise ValueError("Invalid arrival rate or measurement window")
    if c.get("bin_width") is not None and (not math.isfinite(c["bin_width"]) or c["bin_width"] <= 0):
        raise ValueError("Invalid pilot bin width")
    if type(c["replications"]) is not int or c["replications"] < 1:
        raise ValueError("replications must be a positive integer")
    if type(c["base_seed"]) is not int or c["base_seed"] < 0:
        raise ValueError("base_seed must be a non-negative integer")
    if c["kind"] == "network":
        if not isinstance(c["p"], (int, float)) or not math.isfinite(c["p"]) or not 0 <= c["p"] < 1:
            raise ValueError("p must satisfy 0 <= p < 1")
        if set(c["resources"]) != {"Ingress", "CPU", "Disk"}:
            raise ValueError("Network requires Ingress, CPU and Disk")
        for spec in c["resources"].values():
            StationConfig.from_any(spec)
        if c["resources"]["Ingress"]["c"] != 1:
            raise ValueError("Ingress requires one server")
    else:
        if set(c["resources"]) != {"Queue"}:
            raise ValueError("Single model requires one Queue")
        spec = c["resources"]["Queue"]
        QueueNodeLP(99, "Queue", spec["c"], spec["B"], spec["mean_service_s"])
        servers, capacity = spec["c"], spec["B"]
        checks = {
            "MM1": servers == 1 and capacity is None,
            "MM1K": servers == 1 and capacity is not None,
            "MMinf": servers is None and capacity is None,
            "MMnn": servers is not None and capacity == servers,
            "MMc": servers is not None and capacity is None,
            "MMcK": servers is not None and capacity is not None,
        }
        if not checks.get(c["model"], False):
            raise ValueError("Model name does not match c/B")
        if capacity is None and servers is not None and c["alpha"] >= servers / spec["mean_service_s"]:
            raise ValueError("Infinite-buffer steady-state experiments require alpha < c*mu")


def source_hashes():
    """Record the current simulation code and runner, relative to the repo root."""
    root = Path(__file__).resolve().parents[1]
    paths = list((root / "src" / "spe_sim").rglob("*.py"))
    paths += list((root / "src" / "bkitevsim").rglob("*.py"))
    paths.append(Path(__file__).resolve())
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}


def simulate(c, seed):
    collector = MetricsCollector(c["t0"], c["t1"], c["resources"], c.get("bin_width"))
    if c["kind"] == "network":
        net = build_network(alpha=c["alpha"], p=c["p"], end_time=c["tend"],
            ingress=c["resources"]["Ingress"], cpu=c["resources"]["CPU"],
            disk=c["resources"]["Disk"], streams=make_streams(seed), metrics=collector)
        outcome = asdict(net.run())
        status = outcome["status"]
    else:
        net = SingleQueue(c["alpha"], c["resources"]["Queue"], c["tend"], seed, collector)
        outcome = dict(net.run())
        outcome.update(external=net.external, completed=net.completed, dropped=net.dropped,
                       unfinished=net.external-net.completed-net.dropped)
        status = outcome["status"]
    row = dict(status=status, whole_run=outcome)
    if status == "COMPLETED":
        row["metrics"] = collector.finalize(c["tend"])
    return row


def main():
    parser = argparse.ArgumentParser(description="Run the course queueing experiments")
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    configs = load_configs(args.config)
    out = Path(args.output)
    if (out / "runs.jsonl").exists():
        parser.error("Output already contains runs.jsonl; choose a new directory")
    out.mkdir(parents=True, exist_ok=True)
    manifest = dict(python=platform.python_version(), configs=configs, source_sha256=source_hashes(),
        replication_seed="base_seed + replication index (starts at 0)",
        streams="network.make_streams(seed): arrival, routing, service/Ingress, service/CPU, service/Disk")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    failures = 0
    with (out / "runs.jsonl").open("w", encoding="utf-8") as f:
        for c in configs:
            for rep in range(c["replications"]):
                seed = c["base_seed"] + rep
                row = dict(config_id=c["id"], replication=rep, seed=seed)
                try:
                    row.update(simulate(c, seed))
                except Exception as exc:
                    row.update(status="FAILED", reason=f"{type(exc).__name__}: {exc}")
                failures += row["status"] != "COMPLETED"
                f.write(json.dumps(row, allow_nan=False) + "\n")
                f.flush()
                print(c["id"], rep, row["status"], flush=True)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    main()
