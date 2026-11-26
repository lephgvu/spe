"""Single-queue experiments reuse QueueNodeLP and the teacher's event loop."""
from bkitevsim.core import Event, Simulation, SimulationOptions
from .contracts import OperationPayload, Visit, EVENT_ARRIVAL
from .network import SourceLP, make_streams
from .queue_node import QueueNodeLP


class SingleQueue:
    def __init__(self, alpha, resource, end_time, seed, metrics):
        self.metrics = metrics
        self.external = self.completed = self.dropped = 0
        self.sim = Simulation(SimulationOptions(end_time=end_time))
        streams = make_streams(seed)
        self.source = SourceLP(0, alpha, streams.arrival, self.on_external_arrival, end_time)
        self.station = QueueNodeLP(1, "Queue", resource["c"], resource["B"],
            resource["mean_service_s"], service_rng=streams.ingress,
            on_departure=self.on_departure, on_rejected=self.on_rejected,
            on_state_change=metrics.on_state_change)
        self.sim.lps = {0: self.source, 1: self.station}

    def on_external_arrival(self, request, t):
        self.external += 1
        self.metrics.on_external_arrival(request, t)
        visit = Visit(request.request_id, request.request_id + "-Queue-1", "Queue", t)
        self.metrics.on_visit_arrival(request, visit, "Queue", t)
        self.source.send_event(Event(t, 0, 1, EVENT_ARRIVAL, OperationPayload(request=request, visit=visit)))

    def on_departure(self, request, visit, node, t):
        self.completed += 1
        self.metrics.on_visit_departure(request, visit, node, t)
        request.outcome, request.terminal_t = "COMPLETED", t
        self.metrics.on_terminal(request, t)

    def on_rejected(self, request, visit, node, t):
        self.dropped += 1
        self.metrics.on_visit_rejected(request, visit, node, t)
        request.outcome, request.terminal_t, request.drop_node = "DROPPED", t, node
        self.metrics.on_terminal(request, t)

    def run(self):
        return self.sim.run()
