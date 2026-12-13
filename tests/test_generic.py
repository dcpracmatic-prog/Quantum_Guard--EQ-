"""Pruebas genericas de EQG: friccion, camino exhaustivo y layout malla.

Sin circuitos de ninguna teoria concreta: props sinteticas y grafos
genericos (camino, malla 2x4, arista muerta). Deterministas, sin red,
sin backends falsos pesados.
"""
import random

import pytest

from eqg import score
from eqg.friccion_total import (
    MeshLayoutSearch,
    describe_path,
    mesh_circuit_edges,
    path_cost,
    select_layout_exhaustive,
)
from eqg.friccion_total.friction import edge_cost, qubit_cost_v2


class FakeProps:
    """Props minimas: lectura y error de puerta por qubit/arista."""

    def __init__(self, readout, x_err, cz_err):
        self._ro = readout
        self._x = x_err
        self._cz = cz_err

    def readout_error(self, q):
        return self._ro[q]

    def gate_error(self, name, qubits):
        if name == "x":
            return self._x[qubits[0]]
        if name == "cz":
            a, b = qubits
            return self._cz.get((a, b), self._cz.get((b, a), 0.01))
        raise KeyError(name)


def grid_coupling(rows, cols):
    edges = []
    for r in range(rows):
        for c in range(cols):
            q = r * cols + c
            if c + 1 < cols:
                edges.append((q, q + 1))
            if r + 1 < rows:
                edges.append((q, q + cols))
    return edges


def uniform_props(n, ro=0.01, x=0.0005, cz=0.005, coupling=()):
    return FakeProps([ro] * n, [x] * n, {e: cz for e in coupling})


def test_friction_v2_penalizes_dead_cz_edge():
    coupling = [(0, 1), (1, 2), (2, 3)]
    props = uniform_props(4, coupling=coupling)
    props._cz[(1, 2)] = 1.0  # arista muerta
    assert edge_cost(props, 1, 2, w_cz=10.0) > 5.0
    assert path_cost(props, [0, 1, 2, 3], w_cz=10.0) > path_cost(
        uniform_props(4, coupling=coupling), [0, 1, 2, 3], w_cz=10.0)


def test_qubit_cost_v2_orders_by_readout():
    props = FakeProps([0.001, 0.05, 0.2], [0.0005] * 3, {})
    assert qubit_cost_v2(props, 0) < qubit_cost_v2(props, 1) < qubit_cost_v2(props, 2)


def test_exhaustive_path_avoids_dead_edge():
    # Camino 0-1-2-3 con arista muerta 1-2, y rodeo 1-4-5-2 limpio.
    coupling = [(0, 1), (1, 2), (2, 3), (1, 4), (4, 5), (5, 2)]
    props = uniform_props(6, coupling=coupling)
    props._cz[(1, 2)] = 1.0
    path, cost, evaluated = select_layout_exhaustive(
        props, coupling, n=4, w_cz=10.0, n_qubits=6)
    assert len(path) == 4 and len(set(path)) == 4
    assert (1, 2) not in zip(path, path[1:]) and (2, 1) not in zip(path, path[1:])
    assert describe_path(props, path)["max_cz"] < 0.1
    assert evaluated >= 1


def test_mesh_edges_generic_shape():
    edges = mesh_circuit_edges(steps=2)
    assert len(edges) == 32
    assert sum(w for _, _, w in edges) == 64
    assert all(0 <= u < 16 and 0 <= v < 16 for u, v, _ in edges)


def test_mesh_anneal_improves_over_random_layout():
    coupling = grid_coupling(6, 6)
    props = uniform_props(36, coupling=coupling)
    search = MeshLayoutSearch(props, coupling, n_qubits=36, hop_w=1.0)
    edges = mesh_circuit_edges(steps=2)
    rng = random.Random(3)
    start = rng.sample(range(36), 16)
    start_cost = search.objective(start, edges)
    layout, cost = search.anneal(edges, start, iterations=60000, seed=1)
    assert len(set(layout)) == 16
    assert cost < start_cost
    assert search.predicted_cz(layout, edges) <= search.predicted_cz(start, edges)


def test_mesh_objective_prefers_adjacent_assignment():
    coupling = grid_coupling(4, 4)
    props = uniform_props(16, coupling=coupling)
    search = MeshLayoutSearch(props, coupling, n_qubits=16, hop_w=1.0)
    edges = [(0, 1, 2), (1, 2, 2), (2, 3, 2)]
    adjacent = list(range(16))
    scattered = [0, 15, 5, 10] + [q for q in range(16) if q not in (0, 15, 5, 10)]
    assert search.objective(adjacent, edges) < search.objective(scattered, edges)


def test_score_generic_counts():
    result = score({"0101": 50, "1010": 50}, n=4)
    assert result["approximation_ratio"] == pytest.approx(1.0)
    result = score({"0000": 100}, n=4)
    assert result["approximation_ratio"] == pytest.approx(0.0)
