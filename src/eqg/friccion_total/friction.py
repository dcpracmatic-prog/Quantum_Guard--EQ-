"""Friccion total, modular.
v1 (repo EQG): min(1, 6*ro + 60*xerr) por qubit, ignora 2 qubits.
v2 (esta app): por arista CZ + por qubit, con pesos explicitos.
T1/T2: los backends falsos de IBM traen T1=T2=0.0, asi que el termino de
decoherencia queda DESACTIVADO en CPU y se documenta, no se inventa.
El registro real (registro-quantico, ibm_kingston) si trae T2: bajos 13-19 us
en qubits 115/137/88, altos 510-531 us en 13/1/95. Ese dato vive en
registro_t2.py y se usa solo como lista de qubits a evitar, no como numero
de la friccion en CPU.
"""
def _ro(props, q):
    try: return props.readout_error(q)
    except Exception: return 0.03
def _x(props, q):
    try: return props.gate_error("x", [q])
    except Exception: return 0.001
def _cz(props, a, b):
    try: return props.gate_error("cz", [a, b])
    except Exception:
        try: return props.gate_error("cz", [b, a])
        except Exception: return 0.01

def qubit_cost_v1(props, q):
    return min(1.0, 6.0*_ro(props, q) + 60.0*_x(props, q))

def qubit_cost_v2(props, q, w_ro=6.0, w_x=60.0):
    return min(1.0, w_ro*_ro(props, q) + w_x*_x(props, q))

def edge_cost(props, a, b, w_cz=1.0):
    """Costo de una arista CZ. cz=1.0 es arista muerta (FakeFez 27-28)."""
    return w_cz * _cz(props, a, b)

def path_cost(props, path, w_ro=6.0, w_x=60.0, w_cz=1.0):
    """Costo total de un camino: suma qubits + suma aristas CZ."""
    q = sum(qubit_cost_v2(props, x, w_ro, w_x) for x in path)
    e = sum(edge_cost(props, path[i], path[i+1], w_cz) for i in range(len(path)-1))
    return q + e

def describe_path(props, path):
    return {"path": list(path),
            "cz_edges": [round(_cz(props, path[i], path[i+1]), 4) for i in range(len(path)-1)],
            "max_cz": max((_cz(props, path[i], path[i+1]) for i in range(len(path)-1)), default=0.0),
            "ro": [round(_ro(props, x), 4) for x in path]}
