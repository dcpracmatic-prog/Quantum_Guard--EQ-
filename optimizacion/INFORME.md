# Fricción Total — optimización de hardware cuántico

Autor: Arturo Salvador Balderas Hernández
ORCID: https://orcid.org/0009-0002-9090-8778


Trabajo hecho en sandbox por orden de Arturo, 2026-12-11. Sin tocar el repo de GitHub, sin Kaggle, sin gastar QPU.

## 1. Librería instalada y pruebas (sandbox)

- Entorno: `~/workspace/eqg-venv`, Python 3.12.3, qiskit 2.6.3, qiskit-ibm-runtime 0.52.1, qiskit-aer, nbformat/nbconvert.
- Repo EQG clonado en `~/workspace/eqg-audit`, HEAD `ce2c9fa`.
- Pruebas del repo, re-corridas en sandbox: **27 passed en 1.25 s**.

## 2. Módulos (cada uno se puede probar solo)

`~/workspace/eqg-opt/src/friccion_total/`

| Módulo | Qué hace | Estado |
|---|---|---|
| `friction.py` | Fricción v1 (repo) y v2 (qubit + arista CZ). T1/T2 desactivados en CPU porque los backends falsos traen T1=T2=0.0, no se inventa. | OK |
| `layout.py` | Búsqueda de caminos hasta 400, costo parametrizado por fricción. | OK, 1 bug corregido (`props.num_qubits` no existe en BackendProperties) |
| `registro_t2.py` | Dato real de registro-quantico, ibm_kingston, job dbe3e4om94ac738r5q80: T2 bajos 115 (13.79 us), 137 (18.79 us), 88 (19.57 us); altos 13 (510.53 us), 1 (523.85 us), 95 (531.22 us). Solo lista de exclusión para hardware, no número en CPU. | OK |
| `evaluate.py` | Corrida Aer + ruido de calibración falsa, 2048 shots, `score()` del repo. | OK |

## 3. Diagnóstico medido (la causa del fallo)

El layout v1 de EQG en Fez N=8 es `[4,5,6,7,17,27,28,29]`. Su arista 27–28 tiene **error CZ = 1.0** (arista muerta). La fricción v1 no mira CZ, así que la elige como si fuera buena. Ese es el fallo, no el ruido ni las semillas.

## 4. Resultados en CPU (36 runs del notebook + 24 runs del sweep)

Baseline v1 (notebook CPU, 3 semillas, media):
- Fez N=4 p=1: delta +0.0065, z 1.46, NO_PASS
- Fez N=8 p=2: delta **-0.0643**, z -20.5, NO_PASS
- Kingston N=4 p=1: delta +0.0427, z 9.16, PASS
- Kingston N=8 p=2: delta +0.0223, z 7.10, PASS

Fricción v2, peso CZ=1 (`v2_cz1`):
- Fez N=4: delta +0.0101, z 2.26, NO_PASS | N=8: delta -0.0014, z -0.46, NO_PASS
- Kingston N=4: delta +0.0508, z 10.94, PASS | N=8: delta +0.0180, z 5.72, NO_PASS

Fricción v2, peso CZ=10 (`v2_cz10`):
- Fez N=4: delta +0.0090, z 2.02, NO_PASS | N=8: delta -0.0001, z -0.04, NO_PASS
- Kingston N=4: delta +0.0466, z 9.98, PASS | N=8: delta **+0.0249**, z 8.01, **PASS**

## 5. Lectura honesta

- **Lo que sí se arregló:** v2 elimina la arista muerta. Fez N=8 pasa de -0.0643 a ~0.000. Ya no pierde feo.
- **Lo que NO se arregló:** en Fez, v2 solo empata con Qiskit (delta ~0). El layout solo no basta para ganar ahí.
- **Lo que sí mejoró:** Kingston N=8 con CZ=10 pasa de +0.0223 a +0.0249 y sigue PASS en N=4.
- **Límite del experimento:** los ángulos gamma/beta son aleatorios, no optimizados por layout. El AR varía de 0.51 a 0.77 según la semilla. Eso domina más que el layout.

## 6. Qué sigue (sin perder lo que sirve)

1. Optimizar ángulos por layout (no los mismos aleatorios para todos) y volver a medir.
2. Añadir DD (dynamical decoupling) como módulo separado, medido aparte.
3. Solo si CPU pasa en los 2 backends en N=8, gastar 1 job de hardware por backend.
4. No subir nada al repo de GitHub hasta que CPU pase en Fez.

## 7. Paso 1 — ángulos optimizados por layout (CPU, 2026-12-11)

Módulo nuevo `angulos.py`: óptimo exacto sin ruido (statevector) y refinamiento por layout bajo ruido.
- N=4 p=1: AR exacto 0.7934, ángulos [2.674, 1.178]
- N=8 p=2: AR exacto 0.8472, ángulos [0.664, 2.808, 1.243, 0.659]
- Con ángulos óptimos, bajo ruido Fake (1 corrida por celda, SE ~0.003-0.006):
  - Fez N=8: v1 -0.1551 (AR 0.6481 vs Qiskit 0.8032, la arista muerta mata aunque el ángulo sea óptimo) | v2_cz10 +0.0060 (0.8092 vs 0.8032)
  - Kingston N=8: v1 +0.0294 (0.8117 vs 0.7823) | v2_cz10 +0.0325 (0.8148 vs 0.7823)
  - Kingston N=4: v1 +0.0532 | v2 +0.0504
  - Fez N=4: v1 +0.0039 | v2 +0.0049
- Lectura: optimizar ángulos sube a todos (~+0.13 vs ángulos aleatorios), pero no cambia el ranking: v2 sigue empatando en Fez y ganando en Kingston.

## 8. Paso 2 — reloj ciego (patente, módulo `reloj.py`)

Idea de la patente: el snap solo aguanta en arquitectura con reloj; en libre se colapsa (umbral sigma_delta ~0.15-0.30 rad). Traducción a QPU: secuencia periódica fija (XX o XY4) en los huecos, sin medir el circuito, sin retroalimentación, sin observar el estado.
- Experimento de inactividad (Ramsey) con ruido térmico: **INVÁLIDO, no se reporta como resultado.** P(1) sin reloj se quedó en ~0.003-0.04 a 100 us con T2=15 us, cuando debería tender a 0.5. El error térmico no se aplicó a las instrucciones `delay` en Aer en esa construcción. El módulo queda marcado como fallido y por rehacer, no se adorna.
- QAOA N=8 p=2 con DD ciego (ALAP + XX, 16 pulsos X, sin medir), bajo ruido Fake:
  - Fez v2: 0.8205 -> 0.8138 (-0.0067) | Qiskit: 0.8045 -> 0.7971 (-0.0074)
  - Kingston v2: 0.8161 -> 0.8101 (-0.0060) | Qiskit: 0.7849 -> 0.7854 (+0.0005)
- Lectura honesta: el reloj ciego **no ayuda a QAOA aquí**. El circuito es denso, casi no hay tiempo muerto que proteger, y cada pulso X extra mete su propio error. El modelo de ruido Fake no tiene T1/T2, así que no hay decoherencia que suprimir. El reloj solo paga cuando el tiempo muerto es grande frente al tiempo de puerta y T2 es el cuello — esa es la condición de la patente, y este QAOA no la cumple.

## 9. Estado final (sandbox, 2026-12-11)

- Lo que sirve: fricción v2 (evita la arista muerta), ángulos óptimos (suben a todos), Kingston PASS en N=4 y N=8.
- Lo que no sirve: fricción v2 en Fez (empate, no gana), reloj ciego en QAOA denso (empeora ~-0.006), experimento Ramsey térmico (inválido).
- Siguiente paso que sí vale: circuitos con tiempo muerto real (esperas largas entre capas, o Ramsey con ruido térmico bien aplicado) para probar el reloj donde sí debería pagar; y en Fez, buscar otra palanca que no sea solo layout (p. ej. elegir entre descomposiciones por fricción).

## 10. Reloj ciego, prueba exacta (matriz densidad, 2026-12-11)

Módulo nuevo `reloj_exact.py`: se evoluciona la matriz densidad con canales de Kraus exactos de T1/T2, con números del registro real (T2 alto 510 us, bajo 15 us, detuning -27.05 kHz).
- Sin desajuste coherente, el eco no puede ayudar por construcción (el dephasing markoviano no se refocusa): P(0) idéntica con y sin reloj. Ese fue el error del primer modelo.
- Con desajuste fijo -27.05 kHz (registro), el reloj ciego XX sí funciona, y mucho, donde debe:
  - T2 alto 510 us, idle 50 us: sin reloj 0.237 -> XX 0.938
  - T2 alto 510 us, idle 100 us: sin reloj 0.393 -> XX 0.884
  - T2 bajo 15 us, idle 10 us: sin reloj 0.455 -> XX 0.852
  - T2 bajo 15 us, idle 100 us: sin reloj 0.496 -> XX 0.515 (el T2 markoviano pone el techo; el eco no puede recuperar lo que el ruido aleatorio quitó)
- Condición de la patente, cuantificada: el reloj paga cuando el desajuste domina y T2 es largo; no paga cuando T2 es corto. XY4 = XX en estos números.

## 11. Palancas para Fez + consolidado (CPU, 2026-12-11)

- N=12 p=2, ángulos óptimos exactos AR=0.8418 [0.655, 2.813, 1.245, 0.655].
- Búsqueda ancha v2 (2000 caminos) N=12: Fez [4,3,16,23,24,25,37,45,44,43,56,63], max CZ 0.0056; Kingston [50,49,38,29,28,27,26,25,24,23,22,21], max CZ 0.0091.
- N=12, 1 corrida por celda: Fez v2 0.8076 vs Qiskit L1 0.8043 (+0.0033) vs Qiskit L3 0.8149; Kingston v2 0.8104 vs Qiskit L1 0.7894 (+0.0210) vs Qiskit L3 0.8156.
- Consolidado v2+L3 (layout v2 + optimization_level=3, depth 96->77 en N=8, 136->109 en N=12):
  - Fez N=8: v2+L1 0.8156, v2+L3 0.8156, Qiskit L3 0.8240
  - Fez N=12: v2+L1 0.8108, v2+L3 0.8086, Qiskit L3 0.8114
  - Kingston N=8: v2+L1 0.8096, v2+L3 0.8049, Qiskit L3 0.8247
  - Kingston N=12: v2+L1 0.8056, v2+L3 0.8034, Qiskit L3 0.8114
- Lectura: L3 baja la profundidad pero no sube el AR del layout v2 (el recorte es de puertas de 1 qubit, no de CZ). Qiskit L3 le gana a v2 en N=8 por ~+0.01-0.02 y empata en N=12. La ventaja que queda por cazar en Fez no está en el layout ni en L3: está en elegir la descomposición / el orden de puertas por fricción, o en circuitos con tiempo muerto donde el reloj sí pague.
- Estado: el trabajo sigue abierto en `~/workspace/eqg-opt/`, sin tocar GitHub, sin Kaggle, sin QPU.

## 12. Adaptación Qualtran + VQCC/Kaggle (2026-12-11)

- Sí hay material, y se adaptó lo que corre en sandbox.
- Qualtran 0.8.0.dev0 instalado en sandbox desde la copia local (sandbox-run/analysis/qualtran/Qualtran-main). Costos medidos: Toffoli 3 qubits, T=4; Add(QUInt(8)) 16 qubits, T=28, Cliffords 130, call graph And 7 + And† 7 + CNOT 39.
- kickmix NO corre en sandbox: el .so fue compilado para Python 3.13+ (undefined symbol PyObject_ClearManagedDict) y aquí solo hay Python 3.12.3. Los primitivos DQI (gf6_inv, toom3, v4_builder) que dependen de kickmix no se pueden ejecutar aquí. Sus números de Kaggle se usan como referencia: DQI V4 it2 S=2.1608e14, Q=3,788, T=2,006,095; invsqrt V2n6 S=1,210,386.18, Q=173.
- Carga adaptada: cadena de 6 Toffolis (8 qubits, estilo primitivo VQCC), medida por TVD contra la distribución ideal (statevector). 1 corrida por celda, 2048 shots:
  - Fez: v2 L1 TVD 0.1455, v2 L3 0.1411, Qiskit L1 0.1470, Qiskit L3 0.1284 (mejor)
  - Kingston: v2 L1 TVD 0.1289 (mejor), v2 L3 0.1489, Qiskit L1 0.1421, Qiskit L3 0.1455
  - CZ transpilados: 57-72 según layout/nivel. Depth 176-218.
- Lectura honesta: en esta carga Toffoli no hay ventaja clara de fricción; las diferencias de TVD (~0.01-0.02) están al nivel del ruido de muestreo con 2048 shots en 256 resultados. El layout mueve poco cuando el circuito es dominado por 60+ CZ. Lo que sí queda adaptado y reusable: el módulo `qualtran_adapt.py` (costos Qualtran + carga Toffoli) y la métrica TVD para cargas que no son QAOA.

## 13. Auditoria con shots altos + busqueda exhaustiva (2026-12-12, sandbox)

Orden vigente de Arturo: no parar, consolidar autonomamente. Sin tocar
GitHub, sin Kaggle, sin QPU.

### 13.1 Las diferencias de 2048 shots, re-medidas con 200,000

Las ejecuciones de angulos (sec. 7) y consolidado (sec. 11) usaron 1
corrida de 2048 shots por celda (SE ~0.003-0.006), del mismo tamano
que las diferencias reportadas. Re-medido con 200,000 shots por celda,
semilla fija (SE ~0.0003), N=8 p=2, angulos optimos
(`run_auditoria_shots.py`, `auditoria_shots.json`):

| Backend | v2 L1 | v2 L3 | Qiskit L1 (=ingenuo) | Qiskit L3 |
|---|---|---|---|---|
| Fez | 0.814285 | 0.812923 | 0.803373 | 0.821224 |
| Kingston | 0.813566 | 0.812740 | 0.786087 | 0.822824 |

Lectura: el ranking anterior se sostiene y no era ruido. v2 le gana a
Qiskit L1 en los dos (+0.0109 Fez, +0.0275 Kingston) y pierde contra
Qiskit L3 en los dos (-0.0069 Fez, -0.0093 Kingston). Todos con 28 CZ.

### 13.2 La causa: la busqueda, no la friccion

El camino que Qiskit L3 elige tiene costo v2 MENOR que el que v2
encontraba: Fez [141,142,143,136,123,124,125,126] costo 0.5855 vs
v2 [4,3,16,23,24,25,37,45] costo 0.8362; Kingston
[88,89,90,91,98,111,110,109] costo 0.6713 vs v2
[50,49,48,47,57,67,68,69] costo 0.9371. La friccion v2 ya ordenaba
bien; la busqueda truncada (400 caminos, 40 inicios, DFS en orden de
vecinos) nunca llegaba al camino bueno. Ese era el fallo, no el peso
CZ ni la formula.

### 13.3 Arreglo medido: busqueda exhaustiva con poda

`select_layout_exhaustive` en `layout.py`: todos los caminos simples
de longitud n, poda por costo parcial. N=8: 0.03-0.05 s. N=12: ~1 s
(Fez costo 1.008, Kingston 1.0488). Encuentra exactamente el camino
de Qiskit L3 en Kingston y el mismo invertido en Fez.

AR con 200,000 shots (`run_exhaustivo.py`, `exhaustivo_results.json`):

| Backend | exhaustivo L1 | exhaustivo L3 | exhaustivo invertido L1 | Qiskit L3 (13.1) |
|---|---|---|---|---|
| Fez | 0.822106 | 0.821168 | 0.822288 | 0.821224 |
| Kingston | 0.823651 | 0.822746 | 0.823387 | 0.822824 |

Lectura honesta: con la busqueda arreglada, friccion v2 empata o gana
por poco a Qiskit L3 en los dos backends (+0.0011 Fez invertido,
+0.0008 Kingston; ~2 sigma con SE de diferencia ~0.00045, ventaja
chica, no contundente) y le gana claro al v2 truncado (+0.0080 Fez,
+0.0101 Kingston). L1 da igual o mejor que L3 sobre el mismo layout:
el recorte de L3 no ayuda aqui. La ventaja grande no era una friccion
nueva: era buscar completo, y cuesta 0.03 s.

### 13.4 Que sigue

1. Probar exhaustivo en N=12 con 200k shots contra Qiskit L3 (el
   camino ya esta: Fez costo 1.008, Kingston 1.0488).
2. Si N=12 tambien empata/gana, el modulo queda listo para proponer
   al repo EQG (sin subir nada sin orden de Arturo): friccion v2 +
   busqueda exhaustiva, con esta tabla como evidencia.
3. Hardware sigue sin justificarse todavia: primero N=12 en CPU.

### 13.5 N=12 medido (2026-12-12, sandbox, CPU)

Exhaustivo en N=12 p=2, angulos optimos exactos [0.655, 2.813, 1.245,
0.655], 200,000 shots por celda, semilla fija, modelo Fake sin T1/T2,
sin QPU (`run_exhaustivo_n12.py`, `exhaustivo_n12_results.json`).
Busqueda: Fez costo 1.0080 en 0.82 s, Kingston costo 1.0488 en 0.71 s.
Todos con 44 CZ.

| Backend | exhaustivo L1 | exhaustivo L3 | exhaustivo inv. L1 | v2 truncado L1 | Qiskit L3 |
|---|---|---|---|---|---|
| Fez | 0.814368 | 0.813057 | 0.813976 | 0.800155 | 0.813882 |
| Kingston | 0.816491 | 0.815565 | 0.816385 | 0.807195 | 0.815985 |

Lectura honesta: mismo patron que N=8. El exhaustivo L1 empata o gana
por poco a Qiskit L3 en los dos (+0.0005 Fez, +0.0005 Kingston; SE por
celda ~0.00025, diferencia ~1.4 sigma: ventaja chica, no contundente)
y le gana claro al v2 truncado (+0.0142 Fez, +0.0093 Kingston). L1
sigue igual o mejor que L3 sobre el mismo layout. Con N=8 y N=12 en el
mismo sentido, el modulo (friccion v2 + busqueda exhaustiva) queda
listo para proponer al repo EQG, sin subir nada sin orden de Arturo.
No es hardware y no es PASS.

## 14. QPU real y layout tipo malla (2026-12-13)

Prueba QPU 16Q (circuito generico en malla 2x4, 4 variantes, 4096 shots) re-ejecutada
en Kaggle con EQG, ibm_kingston, token del secreto IBM_TOKEN:

- Job dcff54t97ukc738tq3ag, EQG camino L1 vs Qiskit L3: EQG pierde en
  los 4 controles (zz_bat A -0.123 vs -0.158, ideal -0.266; D +0.152 vs
  +0.192, ideal +0.252). EQG 446-467 CZ, Qiskit 345-369 CZ.
- Job dcff747amn1s73asr30g, EQG camino L3 vs Qiskit L3: EQG pierde en
  los 4 (A -0.106 vs -0.161; D +0.169 vs +0.172, casi empate). L3 baja
  EQG a 420-439 CZ, Qiskit sigue en 357-366 CZ.
- Causa: el layout camino elige qubits buenos (costo 1.3058, CZ max
  0.0067) pero el circuito es malla, no camino; el ruteo paga ~70-100
  CZ extra. Qiskit reproduce entre jobs con deriva ~0.05 en C.

Layout tipo malla en CPU (`malla.py`, recocido simulado sobre la
asignacion logico->fisico, objetivo = friccion de las aristas del
circuito + penalizacion por salto de ruteo):

- Objetivo v1 (qubit_w=1, hop=0.03): el termino de lectura dominaba y
  objetivo menor no daba menos CZ. Descartado por medicion.
- Objetivo v2 (qubit_w=0.1, hop_w=0.3, mejor de 15 candidatos por CZ
  transpilado con semilla fija): FakeKingston malla CZ min 347, media
  353.2, contra Qiskit L3 min 345, media 354.5, y camino min 403,
  media 415.8. Empate con Qiskit, gana claro al camino. El layout
  malla de Kingston usa el mismo conjunto de 16 qubits que Qiskit,
  con mejor asignacion logica. FakeFez malla min 360, media 363.0,
  contra Qiskit min 345, media 354.5, y camino min 555, media 566.0.
- Siguiente: simulacion Aer con ruido Fake y, si empata o gana ahi,
  prueba en QPU con autorizacion de Arturo. No es hardware todavia.

### 14.1 Malla en QPU real (2026-12-13, job dcffg1t97ukc738tqff0)

Notebook Kaggle v12, ibm_kingston, 4096 shots, 8 pubs, malla calculada
con calibracion real (12 candidatos, elegido por CZ transpilado):
layout [39,33,53,54,51,52,50,49,55,59,74,75,72,73,58,71], hop_w=1.0,
desde el layout Qiskit. CZ 337 depth 251 contra Qiskit L3 CZ 345-358
depth 270-325. Es el mismo conjunto de 16 qubits que Qiskit, con mejor
asignacion logica por friccion; los arranques aleatorios dieron CZ
389-485, mucho peores.

zz_bat en QPU, mismo lote, malla gana en los 4 controles:
A -0.1869 vs Qiskit -0.1699 (ideal -0.2660), B -0.1869 vs -0.1492
(ideal -0.2614), C -0.1870 vs -0.1687 (ideal -0.2574),
D +0.2001 vs +0.1837 (ideal +0.2524). Error contra ideal reducido
18-34% segun control. Contra el camino L3 anterior: A -0.1057 ->
-0.1869. Primera victoria EQG medida en hardware, en este circuito.

### 14.2 Confirmacion malla en QPU (2026-12-13, job dcffhnlorb1c738v5ec0)

Notebook Kaggle v13, mismo protocolo, malla recalculada con la
calibracion del momento: layout [54,33,53,39,52,50,51,49,55,59,75,74,
72,73,58,71], mismo conjunto de qubits, hop_w=3.0, CZ 338 contra
Qiskit 345-358. Malla gana otra vez en los 4 controles, mismo lote:
A -0.1869 vs -0.1768, B -0.1833 vs -0.1425, C -0.1887 vs -0.1805,
D +0.1835 vs +0.1813. Dos jobs independientes, 8 de 8 controles.
Margenes zz_bat hacia el ideal: A +0.017/+0.010, B +0.038/+0.041,
C +0.018/+0.008, D +0.016/+0.002.
