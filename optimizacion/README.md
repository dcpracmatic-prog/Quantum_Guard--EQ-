# Optimización — Fricción Total

Autor: Arturo Salvador Balderas Hernández
ORCID: https://orcid.org/0009-0002-9090-8778

Módulos modulares de optimización de layout para hardware cuántico,
medidos en CPU con backends falsos de IBM (`FakeFez`, `FakeKingston`,
modelo de ruido de calibración, sin T1/T2). **No es hardware y no es
PASS**: es evidencia en simulador, con números, para decidir si vale
gastar QPU.

## Qué hay

- `friccion_total/friction.py` — fricción v2: costo por qubit (lectura +
  puerta X) + costo por arista CZ. La fricción v1 del repo no miraba CZ
  y elegía una arista muerta (error CZ = 1.0, FakeFez 27–28).
- `friccion_total/layout.py` — búsqueda de caminos, incluida
  `select_layout_exhaustive` (todos los caminos simples con poda por
  costo parcial; N=8 en 0.03–0.05 s, N=12 en ~1 s).
- `friccion_total/angulos.py` — ángulos QAOA óptimos exactos
  (statevector) y refinamiento por layout bajo ruido.
- `friccion_total/reloj.py` / `reloj_exact.py` — reloj ciego: secuencia
  periódica fija (XX/XY4) sin medir el circuito. Paga cuando el
  desajuste coherente domina y T2 es largo; no ayuda en QAOA denso.
- `friccion_total/malla.py` — layout tipo malla: recocido simulado
  sobre la asignación lógico→físico, minimizando la fricción de las
  aristas del circuito más penalización por salto de ruteo. Para
  circuitos con forma de malla, donde el layout camino pierde.
- `friccion_total/qualtran_adapt.py` — costos Qualtran (T-count,
  qubits, call graph) y carga de cadena de Toffolis, estilo VQCC.
- `INFORME.md` — informe completo con todas las mediciones.
- `resultados/` — JSON de cada corrida citada en el informe.

## Evidencia principal (CPU, Fake, 200,000 shots por celda)

Fricción v2 + búsqueda exhaustiva, ángulos QAOA óptimos, contra
Qiskit `optimization_level=3`:

| Backend | Caso | Exhaustivo L1 | Qiskit L3 | Delta |
|---|---|---|---|---|
| Fez | N=8, p=2 | 0.822288 (invertido) | 0.821224 | +0.0011 |
| Kingston | N=8, p=2 | 0.823651 | 0.822824 | +0.0008 |
| Fez | N=12, p=2 | 0.814368 | 0.813882 | +0.0005 |
| Kingston | N=12, p=2 | 0.816491 | 0.815985 | +0.0005 |

Lectura honesta: ventaja chica, no contundente (~1.4–2 sigma), en los
dos backends y en los dos tamaños. Contra Qiskit L1 la ventaja es
clara (+0.011 Fez, +0.028 Kingston en N=8). La causa del fallo
anterior no era la fricción: era la búsqueda truncada (400 caminos),
que nunca llegaba al camino bueno. Buscar completo cuesta 0.03 s.

## Uso

```python
from friccion_total.layout import select_layout_exhaustive
from qiskit_ibm_runtime.fake_provider import FakeFez

backend = FakeFez()
layout, costo, evaluados = select_layout_exhaustive(
    backend.properties(), backend.coupling_map.get_edges(), n=8, w_cz=10.0
)
print(layout, costo)
```

## Evidencia en QPU real (ibm_kingston, 2026-12-13)

Circuito generico de 16 qubits, malla 2x4, 4 controles, 4096 shots, comparación
dentro del mismo lote contra Qiskit `optimization_level=3`:

- Layout camino EQG L1 (job `dcff54t97ukc738tq3ag`): pierde en los 4
  controles, 446-467 CZ contra 345-369 de Qiskit.
- Layout camino EQG L3 (job `dcff747amn1s73asr30g`): pierde en los 4,
  420-439 CZ contra 357-366. El problema es la forma, no el nivel.
- Layout malla EQG L3 (job `dcffg1t97ukc738tqff0`): **gana en los 4**,
  337 CZ contra 345-358. zz_bat A -0.1869 vs -0.1699 (ideal -0.2660),
  B -0.1869 vs -0.1492, C -0.1870 vs -0.1687, D +0.2001 vs +0.1837.
- Confirmación, job independiente `dcffhnlorb1c738v5ec0`: **gana otra
  vez en los 4**, 338 CZ. A -0.1869 vs -0.1768, B -0.1833 vs -0.1425,
  C -0.1887 vs -0.1805, D +0.1835 vs +0.1813.

Dos jobs, 8 de 8 controles. La malla usa el mismo conjunto de qubits
que Qiskit, con mejor asignación lógica guiada por fricción.
Resumen generico en `resultados/qpu/malla_qpu_resumen.json`, detalle en `INFORME.md` sec. 14.
