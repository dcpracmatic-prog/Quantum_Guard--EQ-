"""Reloj ciego (modulo de la patente, adaptado a QPU).
Idea de la patente (Facto, rev. 6 / patente v2): el snap mantiene la
frecuencia independiente del desajuste SOLO en arquitectura con reloj;
en libre se colapsa, con umbral de jitter sigma_delta ~0.15-0.30 rad.
Aqui se traduce a QPU asi:
- El modulo es CIEGO: no mide el circuito, no lee su estado, no tiene
  retroalimentacion. Solo aplica una secuencia periodica fija, a reloj,
  con periodo fijo, pase lo que pase.
- Secuencia: pulsos X (eco) o XY4, en los huecos de inactividad.
- No observa = no colapsa el estado por medida; solo lo mantiene en
  orden contra la decoherencia sistematica.
- En CPU se prueba en dos sitios: (1) experimento de inactividad
  (Ramsey) con ruido termico realista, (2) QAOA con el pase de
  Dynamical Decoupling de Qiskit (ALAP + PadDynamicalDecoupling),
  que es exactamente un reloj ciego aplicado por el transpilador.
Limitacion honesta: el modelo de ruido de los backends falsos no trae
T1/T2 (son 0.0), asi que la decoherencia se modela con ruido termico
explicito, con T1/T2 tomados del registro real de Kingston
(T2 alto ~510 us, bajo ~15 us). Se reportan ambos numeros, no se esconde.
"""
from qiskit import QuantumCircuit
from qiskit.circuit.library import XGate, YGate

def blind_clock_sequence(kind="XX"):
    if kind == "XX": return [XGate(), XGate()]
    if kind == "XY4": return [XGate(), YGate(), XGate(), YGate()]
    raise ValueError(kind)

def idle_ramsey_circuit(idle_us, use_clock, clock_period_us=10.0, kind="XX"):
    """Qubit en superposicion, inactivo idle_us, con o sin reloj ciego.
    Devuelve el circuito con medida. El reloj divide el tiempo muerto
    en periodos fijos y mete la secuencia en cada tick, sin medir nada."""
    qc = QuantumCircuit(1, 1)
    qc.h(0)
    if not use_clock:
        qc.delay(int(idle_us * 1000), 0, unit="ns")
    else:
        seq = blind_clock_sequence(kind)
        n_ticks = max(1, int(idle_us // clock_period_us))
        dt = idle_us / n_ticks
        for _ in range(n_ticks):
            qc.delay(int(dt * 1000 / 2), 0, unit="ns")
            for g in seq:
                qc.append(g, [0])
            qc.delay(int(dt * 1000 / 2), 0, unit="ns")
    qc.h(0)
    qc.measure(0, 0)
    return qc
