"""Steady-state references for the six independent single-queue models."""
import math


def reference(config):
    spec = config["resources"]["Queue"]
    lam, mu = config["alpha"], 1.0 / spec["mean_service_s"]
    c, b = spec["c"], spec["B"]
    if lam == 0:
        return dict(R=None, W=None, P_drop=0.0, X=0.0, L=0.0, Lq=0.0,
                    U_max=0.0 if c is not None else None)
    offered = lam / mu
    if c is None:
        return dict(R=1/mu, W=0.0, P_drop=0.0, X=lam, L=offered, Lq=0.0, U_max=None)
    if b is not None:
        weights = [1.0]
        for k in range(1, b+1):
            weights.append(weights[-1] * lam / (min(k, c) * mu))
        total = sum(weights)
        prob = [w / total for w in weights]
        loss = prob[-1]
        throughput = lam * (1-loss)
        population = sum(k*v for k, v in enumerate(prob))
        waiting = sum(max(0, k-c)*v for k, v in enumerate(prob))
        utilization = sum(min(k, c)*v for k, v in enumerate(prob)) / c
        return dict(R=population/throughput, W=waiting/throughput, P_drop=loss,
                    X=throughput, L=population, Lq=waiting, U_max=utilization)
    rho = offered / c
    if rho >= 1:
        raise ValueError("No steady-state reference for lambda >= c*mu")
    p0 = 1 / (sum(offered**k / math.factorial(k) for k in range(c))
        + offered**c / (math.factorial(c) * (1-rho)))
    p_wait = p0 * offered**c / (math.factorial(c) * (1-rho))
    lq = p_wait * rho / (1-rho)
    w = lq / lam
    return dict(R=w+1/mu, W=w, P_drop=0.0, X=lam, L=lq+offered, Lq=lq, U_max=rho)
