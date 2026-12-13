"""Seleccion de layout por camino, parametrizada por friccion.
Misma busqueda que EQG v1 (hasta 400 caminos, desde los qubits de menor
friccion), pero el costo del camino lo decide friction.py, no el codigo.
"""
from .friction import qubit_cost_v2, path_cost

def select_layout(props, coupling, n, w_ro=6.0, w_x=60.0, w_cz=1.0, max_paths=400, n_qubits=156):
    # qubits ordenados por costo de qubit (v2)
    order = sorted(range(n_qubits), key=lambda q: qubit_cost_v2(props, q, w_ro, w_x))
    adj = {}
    for a, b in coupling:
        adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    best, best_cost, tried = None, float("inf"), 0
    # busqueda DFS simple de caminos de longitud n, desde los mejores qubits
    def dfs(path, visited):
        nonlocal best, best_cost, tried
        if tried >= max_paths or best_cost == 0: return
        if len(path) == n:
            tried += 1
            c = path_cost(props, path, w_ro, w_x, w_cz)
            if c < best_cost: best, best_cost = list(path), c
            return
        for nb in adj.get(path[-1], []):
            if nb not in visited:
                visited.add(nb); path.append(nb); dfs(path, visited); path.pop(); visited.remove(nb)
                if tried >= max_paths: return
    for start in order[:40]:
        dfs([start], {start})
        if tried >= max_paths: break
    return best

def select_layout_exhaustive(props, coupling, n, w_ro=6.0, w_x=60.0,
                             w_cz=10.0, n_qubits=156):
    """Busqueda exhaustiva de caminos simples de longitud n, con poda
    por costo parcial (branch and bound). La busqueda anterior cortaba
    en 400 caminos desde 40 inicios y nunca llegaba al camino bueno:
    medido el 2026-12-12, el camino que Qiskit L3 elige tiene costo
    v2 menor que el de v2 en Fez (0.586 vs 0.836) y Kingston
    (0.671 vs 0.937); la friccion ordenaba bien, la busqueda no llegaba.
    Devuelve (camino, costo, caminos_completos_evaluados).
    """
    from .friction import qubit_cost_v2, edge_cost
    qcost = [qubit_cost_v2(props, q, w_ro, w_x) for q in range(n_qubits)]
    adj = {}
    for a, b in coupling:
        adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    ecost = {}
    for a, b in coupling:
        ecost[(a, b)] = edge_cost(props, a, b, w_cz)
        ecost[(b, a)] = ecost[(a, b)]
    best, best_cost, evaluated = None, float("inf"), 0
    # inicios ordenados por costo de qubit: encuentra un buen camino
    # pronto y la poda trabaja desde el principio
    for start in sorted(range(n_qubits), key=lambda q: qcost[q]):
        if qcost[start] >= best_cost:
            continue
        stack = [([start], {start}, qcost[start])]
        while stack:
            path, visited, cost = stack.pop()
            if cost >= best_cost:
                continue
            if len(path) == n:
                evaluated += 1
                if cost < best_cost:
                    best, best_cost = list(path), cost
                continue
            for nb in adj.get(path[-1], []):
                if nb not in visited:
                    stack.append((path + [nb], visited | {nb},
                                  cost + qcost[nb] + ecost[(path[-1], nb)]))
    return best, best_cost, evaluated
