# Design and implementation views

All diagrams reflect the current source under src/. Each image contains the
technical diagram only; explanatory captions are kept in this document.

## Architecture

![Architecture](diagrams/architecture.png)

Arrows express their named data/execution dependency. run_experiments.py creates
a fresh Network/SingleQueue and MetricsCollector, invokes the scheduler and
saves the returned data. analyze_results.py reads saved runs; theory.py supplies
references only for the single-queue validation. Logical CPU/Disk resources are
not host OS threads or a distributed deployment.

## Queueing network

![Queueing network](diagrams/network.png)

This view shows request routing rather than every control message. RouterLP
mediates transfers, admission ACKs and visit completion. Source/Sink are logical
roles, not service stations. Full stations drop requests without retry.

## Model classes

![Model classes](diagrams/classes_model.png)

The hollow triangle points to the parent class. Solid associations show selected
object references; fields/methods are deliberately limited to the model's main
interfaces. Simulation stores registered LPs. SingleQueue reuses SourceLP,
QueueNodeLP and MetricsCollector rather than implementing six simulators.
Network uses three QueueNodeLP instances; the facade no longer has source or
stations attributes. Callback wiring is performed by the model builder.

## Request and operation data

![Data and operations](diagrams/classes_data.png)

Request/Visit is a logical association through request_id, not a Python object
reference. OperationPayload may reference one Visit or none. OperationManager
holds pending OperationRecords and resolves their admission Futures. RouterLP
owns separate visit-completion Futures. NetworkResult reports whole-run counts;
MetricsCollector selects requests by external arrival time for measurement.

[Editable source](diagrams/SPE.drawio) contains all four pages. The current Drive
copy is available through the draw.io link in README. Exports use Arial and
exclude standalone titles, subtitles and descriptive footnotes.
