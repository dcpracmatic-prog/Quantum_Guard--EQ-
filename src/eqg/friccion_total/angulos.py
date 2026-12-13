"""Optimizacion de angulos QAOA, modular y ciega al layout en lo ideal.
En un circuito ideal, permutar los qubits no cambia el AR: el optimo de
angulos es el mismo para cualquier layout. Por eso se optimiza UNA vez por
(N,p) sin ruido (statevector, exacto y rapido), y despues se refina POR
layout bajo ruido: el ruido rompe la simetria y el mejor angulo puede
moverse segun el layout. Nada se optimiza mirando el hardware real.
"""
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

def circuit_nm(n, p, gammas, betas):
    qc = QuantumCircuit(n)
    qc.h(range(n))
    for layer in range(p):
        for q in range(n - 1):
            qc.cx(q, q + 1); qc.rz(-2 * float(gammas[layer]), q + 1); qc.cx(q, q + 1)
        for q in range(n): qc.rx(2 * float(betas[layer]), q)
    return qc

def ar_exact(n, p, angles):
    gammas, betas = angles[:p], angles[p:]
    sv = Statevector(circuit_nm(n, p, gammas, betas))
    tot = 0.0
    for bits, pr in sv.probabilities_dict().items():
        # qiskit: bits[0] es el qubit n-1; el corte del camino usa bits adyacentes
        b = bits[::-1]
        tot += pr * sum(1 for i in range(n - 1) if b[i] != b[i + 1])
    return tot / (n - 1)

def optimize_angles(n, p, seed=0, n_random=200):
    """Busqueda aleatoria + Nelder-Mead. Devuelve (mejores angulos, AR exacto)."""
    from scipy.optimize import minimize
    rng = np.random.default_rng(seed)
    best, best_ar = None, -1.0
    for _ in range(n_random):
        a = np.concatenate([rng.uniform(0, np.pi, p), rng.uniform(0, np.pi / 2, p)])
        ar = ar_exact(n, p, a)
        if ar > best_ar: best, best_ar = a, ar
    res = minimize(lambda a: -ar_exact(n, p, a), best, method="Nelder-Mead",
                   options={"maxiter": 200, "xatol": 1e-3, "fatol": 1e-4})
    if -res.fun > best_ar: best, best_ar = res.x, -res.fun
    return best, float(best_ar)
