"""Evaluacion en CPU (Aer + ruido de calibracion falsa). Reusa los AR de
Qiskit-default del notebook CPU (mismos circuitos y semillas) como base,
para no gastar tiempo en volver a correrlos."""
import json, math, numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel
from eqg import score

SHOTS = 2048
def workload(n, p, seed):
    rng = np.random.default_rng(seed)
    g = rng.uniform(.25, .85, size=p); be = rng.uniform(.15, .45, size=p)
    qc = QuantumCircuit(n, n); qc.h(range(n))
    for layer in range(p):
        for q in range(n-1):
            qc.cx(q, q+1); qc.rz(-2*float(g[layer]), q+1); qc.cx(q, q+1)
        for q in range(n): qc.rx(2*float(be[layer]), q)
    qc.measure(range(n), range(n)); return qc

def run_layout(backend, sim, qc, layout):
    isa = transpile(qc, backend, initial_layout=layout, optimization_level=1)
    counts = sim.run(isa, shots=SHOTS).result().get_counts()
    s = score(counts, qc.num_qubits)
    return s["approximation_ratio"], s["standard_error"], isa.depth()

def verdict(delta, se):
    z = delta/se if se else float("inf"); lower = delta - 1.96*se
    return {"delta": round(delta,4), "se": round(se,4), "z": round(z,2),
            "lower": round(lower,4), "verdict": "PASS" if (delta>=0.02 and z>=2 and lower>0.006) else "NO_PASS"}
