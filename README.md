# EQG

Autor: Arturo Salvador Balderas Hernández
ORCID: https://orcid.org/0009-0002-9090-8778
Versión: 0.2.0

                                          [![EQG tests](https://github.com/dcpracmatic-prog/Quantum_Guard--EQ-/actions/workflows/tests.yml/badge.svg)](https://github.com/dcpracmatic-prog/Quantum_Guard--EQ-/actions/workflows/tests.yml)

**Una carga cuántica. Un layout físico elegido con datos del backend. Un score para entender el resultado.**

<p align="center">
  <img src="assets/eqg-flow.svg" alt="Ilustración del flujo de EQG: calibración, selección de layout, ejecución, score y validación opcional" width="100%">
</p>

<details>
<summary><strong>¿Qué está eligiendo EQG?</strong></summary>

Un backend tiene cúbits físicos conectados entre sí y cada uno reporta características de calibración. EQG usa esa información para elegir un layout conectado para la carga, en lugar de asignar los cúbits lógicos sin considerar el estado físico reportado.

La ilustración es explicativa: no representa una calibración ni una ejecución específica.

</details>

<details>
<summary><strong>¿Qué pasa durante la ejecución?</strong></summary>

EQG prepara el circuito para el backend y envía un trabajo. El proveedor ejecuta el circuito y devuelve mediciones; EQG calcula el score definido para la carga. El envío consume presupuesto del proveedor y puede esperar en cola.

La validación es opcional: compara el layout seleccionado con un layout de referencia y produce un veredicto según los umbrales configurados.

</details>

## Instalar

```bash
pip install git+https://github.com/dcpracmatic-prog/Quantum_Guard--EQ-.git
# o, desde un clon local:
pip install .
```

## Python

Con un backend conectado y tu circuito preparado:

```python
from eqg import select_layout, run

layout = select_layout(backend, n=4)
result = run(backend, circuit, shots=2048, layout=layout)
print(result["score"])
```

El score incluido mide la razón de aproximación de MaxCut sobre un camino. Para otra función objetivo, usa las mediciones y calcula el score correspondiente.

## Ejecutar desde la terminal

Configura `IBM_QUANTUM_TOKEN` e `IBM_QUANTUM_INSTANCE` en el entorno, revisa `config/eqg.yaml` y habilita explícitamente `execution.confirm_spend: true` solo después de revisar el consumo.

```bash
run_eqg --config config/eqg.yaml
```

## Alcance

La selección es heurística y depende de la topología, la calibración disponible y la carga. EQG no garantiza una mejora universal ni elimina las colas del proveedor.

## Licencia

Elastic License 2.0. Consulta `LICENSE`.

## Optimización (Fricción Total)

Trabajo de optimización de layout medido en CPU con backends falsos.
El código vive en el paquete instalable, `eqg.friccion_total`
(fricción, camino exhaustivo, malla, ángulos, reloj); el informe y
los resultados están en [`optimizacion/`](optimizacion/README.md):
fricción v2 (incluye el
error CZ de cada arista, que la v1 no miraba) + búsqueda exhaustiva
de caminos. En N=8 y N=12, con 200,000 shots por celda, empata o gana
por poco a Qiskit `optimization_level=3` en FakeFez y FakeKingston
(ventaja chica, no hardware, no PASS). Informe completo y resultados
en `optimizacion/INFORME.md` y `optimizacion/resultados/`.

En QPU real (ibm_kingston, 2026-12-13, circuito genérico de 16 qubits
en malla 2x4, 4096 shots), el layout tipo malla ganó contra Qiskit
`optimization_level=3` en **12 de 12 controles, en tres jobs
independientes** (`dcffg1t97ukc738tqff0`, `dcffhnlorb1c738v5ec0` y
`dcfg060m0k8s738nousg`), con 337-338 CZ contra 345-358 y error
relativo contra el ideal de 0.289 contra 0.337 de Qiskit en la
batería completa. El layout camino perdió 0 de 8 en los dos jobs
anteriores: la forma del layout tiene que ser la forma del circuito.
Resumen en `optimizacion/resultados/qpu/malla_qpu_resumen.json`.

## Uso rápido: layout tipo malla

```python
from eqg.friccion_total import MeshLayoutSearch, mesh_circuit_edges

from qiskit import transpile

search = MeshLayoutSearch(backend.properties(),
                          backend.coupling_map.get_edges(),
                          n_qubits=backend.num_qubits, hop_w=1.0)
edges = mesh_circuit_edges(steps=2)  # aristas de tu circuito, con peso
# Punto de partida: el layout que elige Qiskit nivel 3
inicial = transpile(circuito, backend, optimization_level=3,
                    seed_transpiler=42).layout.initial_layout.get_physical_bits()
layout, costo = search.anneal(edges, inicial, iterations=150000)
```

Para circuitos en camino, `eqg.friccion_total.select_layout_exhaustive`
busca todos los caminos simples con poda por costo de fricción.

Los módulos `eqg.security` y `eqg.privacy` son opcionales y no forman
parte del flujo por defecto de `run`: se importan explícitamente si se
quieren usar.

## Pruebas

34 pruebas automáticas, incluidas pruebas genéricas de fricción,
camino exhaustivo y layout malla con grafos sintéticos:

```bash
python -m pytest
```
