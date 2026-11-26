"""Window-based counters and time integrals, shared by network and single queues."""


class MetricsCollector:
    """Measure cohort outcomes and completion-window throughput separately.

    Cohort membership uses external arrivals in [t0,t1). Response/loss follow
    that cohort through the caller's follow-up time. Utilization and population
    are integrated over [t0,t1); throughput counts completions in that window.
    The caller supplies valid times/resources and finalizes after the run.
    """
    def __init__(self, t0, t1, resources, bin_width=None):
        self.t0, self.t1 = t0, t1
        self.resources = resources
        self.cohort = {}
        self.completed = self.dropped = self.exits = 0
        self.response_sum = 0.0
        self.bin_width, self.bins = bin_width, {}
        self.nodes = {name: dict(last=0.0, nq=0, ns=0, area_q=0.0, area_s=0.0,
            arrivals=0, rejected=0, departures=0, samples=0, waiting=0.0, response=0.0)
            for name in resources}

    def on_external_arrival(self, request, t):
        """Enroll only external requests born inside the measurement window."""
        if self.t0 <= t < self.t1:
            if request.request_id in self.cohort:
                raise AssertionError("Duplicate external request")
            self.cohort[request.request_id] = None

    def on_terminal(self, request, t):
        """Count window completions, then update outcomes of cohort members."""
        if request.outcome == "COMPLETED" and self.t0 <= t < self.t1:
            self.exits += 1
        if request.request_id not in self.cohort:
            return
        if self.cohort[request.request_id] is not None:
            raise AssertionError("Duplicate terminal outcome")
        self.cohort[request.request_id] = request.outcome
        if request.outcome == "COMPLETED":
            self.completed += 1
            self.response_sum += t - request.external_arrival_t
        elif request.outcome == "DROPPED":
            self.dropped += 1
        else:
            raise ValueError("Unknown terminal outcome")

    def on_state_change(self, node, t, nq, ns):
        v = self.nodes[node]
        if t < v["last"]:
            raise AssertionError("Station time went backwards")
        spec = self.resources[node]
        assert nq >= 0 and ns >= 0
        assert spec["c"] is None or ns <= spec["c"]
        assert spec["B"] is None or nq + ns <= spec["B"]
        if self.bin_width is not None:
            start = v["last"]
            while start < t:
                index = int(start / self.bin_width)
                end = min(t, (index + 1) * self.bin_width)
                cell = self.bins.setdefault((node, index), [0.0, 0.0, 0.0])
                cell[0] += (end-start) * v["nq"]
                cell[1] += (end-start) * v["ns"]
                cell[2] += end-start
                start = end
        # Integrate the saved state, then store the new state.
        dt = max(0.0, min(t, self.t1) - max(v["last"], self.t0))
        v["area_q"] += dt * v["nq"]
        v["area_s"] += dt * v["ns"]
        v.update(last=t, nq=nq, ns=ns)

    def on_visit_arrival(self, request, visit, node, t):
        if self.t0 <= t < self.t1:
            self.nodes[node]["arrivals"] += 1

    def on_visit_rejected(self, request, visit, node, t):
        if self.t0 <= t < self.t1:
            self.nodes[node]["rejected"] += 1

    def on_visit_departure(self, request, visit, node, t):
        v = self.nodes[node]
        if self.t0 <= t < self.t1:
            v["departures"] += 1
        if self.t0 <= visit.arrival_t < self.t1:
            v["samples"] += 1
            v["waiting"] += visit.start_t - visit.arrival_t
            v["response"] += t - visit.arrival_t

    def close_window(self):
        for name, v in self.nodes.items():
            if v["last"] < self.t1:
                self.on_state_change(name, self.t1, v["nq"], v["ns"])

    def finalize(self, tend=None):
        """Close time integrals and return metrics, sample counts and unfinished."""
        if tend is not None:
            for node, v in self.nodes.items():
                self.on_state_change(node, tend, v["nq"], v["ns"])
        self.close_window()
        duration = self.t1 - self.t0
        station = {}
        for name, v in self.nodes.items():
            c = self.resources[name]["c"]
            station[name] = dict(U=v["area_s"] / (c * duration) if c is not None else None,
                L=(v["area_q"] + v["area_s"]) / duration, Lq=v["area_q"] / duration,
                X=v["departures"] / duration,
                P_b=v["rejected"] / v["arrivals"] if v["arrivals"] else None,
                W=v["waiting"] / v["samples"] if v["samples"] else None,
                R=v["response"] / v["samples"] if v["samples"] else None,
                arrivals=v["arrivals"], rejected=v["rejected"], samples=v["samples"])
        u = {name: v["U"] for name, v in station.items() if v["U"] is not None}
        n = len(self.cohort)
        unfinished = sum(value is None for value in self.cohort.values())
        assert n == self.completed + self.dropped + unfinished
        maximum = max(u.values()) if u else None
        result = dict(N=n, completed=self.completed, dropped=self.dropped, unfinished=unfinished,
            R=self.response_sum / self.completed if self.completed else None,
            P_drop=self.dropped / n if n else None, X=self.exits / duration,
            U_max=maximum, bottlenecks=[name for name, value in u.items() if abs(value-maximum) < 1e-12],
            stations=station)
        if self.bin_width is not None:
            result["trajectory"] = [dict(node=node, t=index*self.bin_width,
                Lq=area[0]/area[2], busy=area[1]/area[2])
                for (node, index), area in self.bins.items() if area[2] > 0]
        return result
