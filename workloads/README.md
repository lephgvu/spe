# Workload definitions

The network source samples exponential interarrival times at rate alpha,
producing a Poisson external arrival process. Each station samples independent
exponential service durations using its configured mean. After CPU service, a
routing draw sends the request to Disk with probability p or Sink otherwise.
Disk always returns the request to CPU. The model samples these values while
running; no separate workload file or external traffic generator is required.

The smoke configuration uses alpha=40 requests/s and p=0.3. Ingress/CPU/Disk
service means are 0.005/0.020/0.030 s per visit, with c=1/2/1 and B=20/40/20.
These are simulated service resources and assumed workload parameters, not
measured characteristics of the computer running Python.

Seed 261 initializes separate arrival, routing and service random streams.
It makes the run repeatable; it does not make the workload deterministic in
the same sense as the scripted arrivals and fixed service times in trace tests.
The number of arrivals over 10 s is random, not fixed to alpha*10.

The smoke run uses [1,9) for measurement and runs to time 10 while keeping the
source active. This short run checks the pipeline. It is not evidence that
one second of warm-up is adequate for the main performance study.

## Single-queue validation workload

The six-model suite reuses the external Poisson source and exponential service
sampler with a single station. Here alpha is lambda, the arrival rate at that
station. Mean service is 0.1 s per server for every case. The suite varies c,
B and arrival rate according to configs/single_validation.json. Unlike the
network, this model has no routing or feedback, so analytical single-station
references apply under the stated assumptions. Capacities count service and
waiting positions together; null represents unlimited resources/capacity.

## Network pilot

The pilot retains the design's Poisson arrivals, exponential service, routing
probabilities and station resources. It examines BASE, high offered arrival
rate A80 and high feedback P07 using three separate seeds 9001..9003 per case.
Time-bin trajectories begin at zero even though the measurement window begins
at 100. They are initialization diagnostics and do not contribute replications
to the main factor studies.

## Main network factor studies

The main workload changes alpha at fixed p=0.3, or p at fixed alpha=40.
Ingress/CPU/Disk keep c=1/2/1, B=20/40/20 and mean service per visit
0.005/0.020/0.030 s. BASE is shared by both studies. Each CPU completion makes
a fresh routing decision; feedback does not create a new external request.
Seven distinct configurations with ten replications each produce 70 main runs.
