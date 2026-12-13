"""Layout tipo malla: asignacion logico->fisico que minimiza la friccion
de las aristas DEL CIRCUITO, no la de un camino.

Motivo medido en QPU (2026-12-13, ibm_kingston, jobs dcff54t97ukc738tq3ag
y dcff747amn1s73asr30g): el layout camino de friccion v2 elige qubits
buenos (costo 1.3058, CZ max 0.0067) pero el circuito de prueba de 16 qubits es una
malla 2x4, no un camino; el transpilador paga ~70-100 CZ extra de ruteo
(EQG 420-467 CZ vs Qiskit L3 345-369) y pierde en los 4 controles.

Objetivo: suma de costo de qubit v2 + suma sobre aristas del circuito
(peso = numero de RZZ) de [w_cz * suma de errores CZ del camino fisico
mas corto + penalizacion por salto extra]. Busqueda: recocido simulado
con movimientos de intercambio y de reubicacion a vecino libre.
"""
import math, random
from .friction import qubit_cost_v2, _cz

NN_EDGES = [(0,1),(1,2),(2,3),(4,5),(5,6),(6,7),(0,4),(1,5),(2,6),(3,7)]
LONG_EDGES = [(0,7),(3,4),(1,6),(2,5)]

def mesh_circuit_edges(steps=2):
    """Aristas logicas de un circuito en malla 2x4 (16 qubits,
    pares E/I por celda) con peso = numero de RZZ por arista."""
    edges = {}
    def add(u, v):
        key = (min(u, v), max(u, v))
        edges[key] = edges.get(key, 0) + steps
    for c in range(8):
        add(2*c, 2*c+1)                      # E-I interno
    for (u, v) in NN_EDGES:
        add(2*u, 2*v)                        # E-E vecinos
        add(2*u+1, 2*v+1)                    # I-I vecinos
    for (u, v) in LONG_EDGES:
        add(2*u, 2*v)                        # E-E largo alcance
    return [(u, v, w) for (u, v), w in sorted(edges.items())]

class MeshLayoutSearch:
    def __init__(self, props, coupling, n_qubits=156, w_cz=10.0,
                 qubit_w=0.1, hop_w=0.3):
        # Pesos medidos en CPU (2026-12-13): con qubit_w=1 y hop_w=0.03 el
        # termino de lectura dominaba y el objetivo menor NO daba menos CZ
        # transpilados. Con qubit_w=0.1 y hop_w=0.3, el layout malla empata
        # en CZ con Qiskit L3 en FakeKingston (347 vs 345, mejor semilla).
        self.n = n_qubits
        self.w_cz = w_cz
        self.qubit_w = qubit_w
        self.hop_w = hop_w
        self.qcost = [qubit_cost_v2(props, q) for q in range(n_qubits)]
        self.adj = {q: set() for q in range(n_qubits)}
        self.cz = {}
        for a, b in coupling:
            self.adj[a].add(b); self.adj[b].add(a)
            e = _cz(props, a, b)
            self.cz[(a, b)] = e; self.cz[(b, a)] = e
        # distancias y suma de error CZ del camino mas corto (BFS por fuente,
        # desempate por menor error acumulado)
        self.dist = [[10**9]*n_qubits for _ in range(n_qubits)]
        self.path_err = [[0.0]*n_qubits for _ in range(n_qubits)]
        for s in range(n_qubits):
            self.dist[s][s] = 0
            frontier = [s]
            seen = {s}
            d = 0
            while frontier:
                d += 1
                nxt = []
                for u in frontier:
                    for v in self.adj[u]:
                        if v not in seen:
                            seen.add(v)
                            self.dist[s][v] = d
                            self.path_err[s][v] = self.path_err[s][u] + self.cz[(u, v)]
                            nxt.append(v)
                frontier = nxt

    def objective(self, layout, edges):
        """layout: lista logico->fisico. Menor es mejor."""
        total = self.qubit_w * sum(self.qcost[p] for p in layout)
        for u, v, w in edges:
            pu, pv = layout[u], layout[v]
            d = self.dist[pu][pv]
            total += w * (self.w_cz * self.path_err[pu][pv]
                          + self.hop_w * max(0, d - 1))
        return total

    def predicted_cz(self, layout, edges):
        """CZ predichos: 2 por RZZ + 3 por salto extra (SWAP)."""
        total = 0
        for u, v, w in edges:
            d = self.dist[layout[u]][layout[v]]
            total += w * (2 + 3 * max(0, d - 1))
        return total

    def anneal(self, edges, start_layout, iterations=200000, seed=0,
               t0=0.02, t1=0.0002):
        rng = random.Random(seed)
        n_logical = len(start_layout)
        layout = list(start_layout)
        occupied = set(layout)
        cur = self.objective(layout, edges)
        best, best_cost = list(layout), cur
        for it in range(iterations):
            temp = t0 * (t1 / t0) ** (it / iterations)
            if rng.random() < 0.5:
                # intercambio de dos logicos
                i, j = rng.sample(range(n_logical), 2)
                layout[i], layout[j] = layout[j], layout[i]
                new = self.objective(layout, edges)
                if new <= cur or rng.random() < math.exp(-(new - cur) / temp):
                    cur = new
                else:
                    layout[i], layout[j] = layout[j], layout[i]
            else:
                # reubicar un logico a un vecino fisico libre del conjunto
                i = rng.randrange(n_logical)
                old = layout[i]
                candidates = set()
                for p in layout:
                    candidates |= self.adj[p]
                candidates -= occupied
                if not candidates:
                    continue
                new_p = rng.choice(sorted(candidates))
                layout[i] = new_p
                new = self.objective(layout, edges)
                if new <= cur or rng.random() < math.exp(-(new - cur) / temp):
                    cur = new
                    occupied.discard(old); occupied.add(new_p)
                else:
                    layout[i] = old
            if cur < best_cost:
                best, best_cost = list(layout), cur
        return best, best_cost
