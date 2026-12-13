"""Reloj ciego, prueba EXACTA de decoherencia (matriz densidad).
El test anterior en Aer fallo porque el error termico no se aplico a
`delay`. Aqui no se usa Aer para la decoherencia: se evoluciona la
matriz densidad con los canales de Kraus exactos de T1/T2, con los
numeros del registro real de Kingston (T2 alto 510 us, bajo 15 us).
- Estado inicial |+>. Inactivo un tiempo T.
- Sin reloj: el canal de dephasing actua todo el tiempo T.
- Con reloj ciego XX: pulso X a la mitad (eco de espin), sin medir nada,
  sin leer el estado. El X voltea la fase acumulada y la segunda mitad
  la cancela. XY4: X-Y-X-Y en cuartos.
- Medida: tras el segundo H, P(0) ideal = 1. Se reporta P(0) retenida:
  1.0 = sin decoherencia, 0.5 = decoherencia total.
Canales: phase damping p = (1-exp(-t/T2))/2, amplitude damping
gamma = 1-exp(-t/T1). Se aplican con DensityMatrix.evolve(Kraus).
"""
import numpy as np
from qiskit.quantum_info import DensityMatrix, Kraus
from qiskit.quantum_info.operators import Operator

def _phase_damping(t, T2):
    p = (1 - np.exp(-t / T2)) / 2 if T2 > 0 else 0.5
    k0 = np.array([[1, 0], [0, np.sqrt(1 - 2 * p)]], dtype=complex) if p < 0.5 else np.array([[1, 0], [0, 0]], dtype=complex)
    # forma general: K0 = diag(1, sqrt(1-lam)), K1 = diag(0, sqrt(lam)), lam = 1-exp(-t/T2)
    lam = 1 - np.exp(-t / T2)
    k0 = np.array([[1, 0], [0, np.sqrt(1 - lam)]], dtype=complex)
    k1 = np.array([[0, 0], [0, np.sqrt(lam)]], dtype=complex)
    return Kraus([k0, k1])

def _amplitude_damping(t, T1):
    g = 1 - np.exp(-t / T1) if T1 > 0 else 1.0
    k0 = np.array([[1, 0], [0, np.sqrt(1 - g)]], dtype=complex)
    k1 = np.array([[0, np.sqrt(g)], [0, 0]], dtype=complex)
    return Kraus([k0, k1])

def _apply(rho, channel):
    return rho.evolve(channel)

def _h(rho):
    H = Operator(np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2))
    return rho.evolve(H)

def _x(rho):
    return rho.evolve(Operator(np.array([[0, 1], [1, 0]], dtype=complex)))

def _y(rho):
    return rho.evolve(Operator(np.array([[0, -1j], [1j, 0]], dtype=complex)))

def retention(idle_us, T1_us, T2_us, clock=None):
    """P(0) tras H - inactivo - H. clock=None, 'XX' o 'XY4'."""
    rho = DensityMatrix.from_label('0')
    rho = _h(rho)
    if clock is None:
        rho = _apply(rho, _phase_damping(idle_us, T2_us))
        rho = _apply(rho, _amplitude_damping(idle_us, T1_us))
    elif clock == 'XX':
        half = idle_us / 2
        rho = _apply(rho, _phase_damping(half, T2_us)); rho = _apply(rho, _amplitude_damping(half, T1_us))
        rho = _x(rho)
        rho = _apply(rho, _phase_damping(half, T2_us)); rho = _apply(rho, _amplitude_damping(half, T1_us))
        rho = _x(rho)
    elif clock == 'XY4':
        q = idle_us / 4
        for gate in (_x, _y, _x, _y):
            rho = _apply(rho, _phase_damping(q, T2_us)); rho = _apply(rho, _amplitude_damping(q, T1_us))
            rho = gate(rho)
    else:
        raise ValueError(clock)
    rho = _h(rho)
    return float(np.real(rho.data[0, 0]))

def retention_detuning(idle_us, T1_us, T2_us, det_khz, clock=None):
    """Igual que retention, pero con desajuste COHERENTE fijo (detuning),
    el que el eco si puede refocusear. det_khz: del registro
    (registro-quantico README: det ~ -27.05 kHz). La fase acumulada es
    2*pi*det*t. Sin reloj, esa fase destruye la coherencia; con XX a la
    mitad, se cancela. El canal markoviano de T2 sigue actuando y pone
    el techo: el eco no puede recuperar lo que el ruido aleatorio quito.
    """
    import numpy as np
    from qiskit.quantum_info import Operator
    def rz_phase(t_us):
        phi = 2 * np.pi * det_khz * 1e3 * t_us * 1e-6
        return Operator(np.array([[np.exp(-1j*phi/2), 0], [0, np.exp(1j*phi/2)]], dtype=complex))
    def segment(rho, t_us):
        rho = rho.evolve(rz_phase(t_us))
        rho = _apply(rho, _phase_damping(t_us, T2_us))
        rho = _apply(rho, _amplitude_damping(t_us, T1_us))
        return rho
    rho = DensityMatrix.from_label('0')
    rho = _h(rho)
    if clock is None:
        rho = segment(rho, idle_us)
    elif clock == 'XX':
        rho = segment(rho, idle_us/2); rho = _x(rho)
        rho = segment(rho, idle_us/2); rho = _x(rho)
    elif clock == 'XY4':
        for gate in (_x, _y, _x, _y):
            rho = segment(rho, idle_us/4); rho = gate(rho)
    rho = _h(rho)
    return float(np.real(rho.data[0, 0]))
