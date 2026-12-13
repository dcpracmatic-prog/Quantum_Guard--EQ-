"""Adaptacion Qualtran + VQCC (Kaggle) al caso Friccion Total.
Hechos, no promesas:
- Qualtran 0.8.0.dev0 instalado en sandbox desde la copia local
  (sandbox-run/analysis/qualtran/Qualtran-main). Importa y da costos.
- kickmix (el .so de la competencia) NO corre en sandbox: fue compilado
  para Python 3.13+ (undefined symbol PyObject_ClearManagedDict) y aqui
  solo hay Python 3.12.3. Los primitivos DQI (gf6_inv, toom3) que dependen
  de kickmix no se pueden ejecutar aqui; sus numeros medidos en Kaggle
  se usan como referencia, no se re-inventan.
- Lo que SI se adapta: el modelo de costos de Qualtran (T-count, qubits,
  call graph) + una carga de trabajo estilo VQCC construida con Toffolis
  (la puerta que domina DQI e invsqrt), ejecutada en Qiskit/Aer con la
  friccion total. Un Toffoli transpilado son varios CZ; ahi es donde el
  layout con friccion CZ deberia ganar.
"""
from qiskit import QuantumCircuit

def qualtran_cost(bloq):
    """(n_qubits, t_count, cliffords, call_graph_counts) de un bloq Qualtran."""
    tc = bloq.t_complexity()
    _, counts = bloq.call_graph()
    return {"bloq": str(bloq), "n_qubits": bloq.signature.n_qubits(),
            "t_count": tc.t, "rotations": tc.rotations, "cliffords": tc.clifford,
            "call_graph": {str(k): v for k, v in counts.items()}}

def toffoli_chain_qiskit(n_toffoli):
    """Cadena de Toffolis sobre un camino, estilo primitivo VQCC.
    Qubits = n_toffoli + 2. H inicial en todos, Toffoli(i, i+1, i+2),
    medida final. Ideal: distribucion computable por statevector."""
    n = n_toffoli + 2
    qc = QuantumCircuit(n, n)
    qc.h(range(n))
    for i in range(n_toffoli):
        qc.ccx(i, i + 1, i + 2)
    qc.measure(range(n), range(n))
    return qc

def toffoli_chain_qiskit_nm(n_toffoli):
    qc = QuantumCircuit(n_toffoli + 2)
    qc.h(range(n_toffoli + 2))
    for i in range(n_toffoli):
        qc.ccx(i, i + 1, i + 2)
    return qc
