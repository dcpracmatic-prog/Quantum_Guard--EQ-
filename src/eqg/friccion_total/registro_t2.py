"""Dato real del registro-quantico (no simulado, no inventado).
Fuente: registro-audit/results.json, ibm_kingston, job dbe3e4om94ac738r5q80.
T2 bajos (evitar): qubits 115 (13.79 us), 137 (18.79 us), 88 (19.57 us).
T2 altos (preferir): 13 (510.53 us), 1 (523.85 us), 95 (531.22 us).
En CPU con backends falsos T1=T2=0, asi que esto NO entra en la friccion
numerica de CPU; entra como lista de exclusion cuando se corra en hardware.
"""
T2_LOW_KINGSTON = {115: 13.79, 137: 18.79, 88: 19.57}
T2_HIGH_KINGSTON = {13: 510.53, 1: 523.85, 95: 531.22}
