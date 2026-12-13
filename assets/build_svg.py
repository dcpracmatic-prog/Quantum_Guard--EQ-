"""Genera assets/eqg-flow.svg con la evidencia medida vigente de EQG 0.2.0.

Autor: Arturo Salvador Balderas Hernández
ORCID: https://orcid.org/0009-0002-9090-8778

Numeros (2026-12-13, ibm_kingston, circuito generico 16 qubits malla
2x4, 4096 shots, comparacion en el mismo lote contra Qiskit L3):
malla 12/12 controles en 3 jobs, 337-338 CZ contra 345-358, error
relativo 0.289 contra 0.337; camino 0/8. CPU Fake: empate/ventaja
chica N=8 y N=12, 200,000 shots/celda, no hardware, no PASS.
"""
import pathlib

W, H = 1200, 1500
BG, CARD, LINE = "#0b1220", "#101a2e", "#1e2b45"
TXT, MUT, GRN, BLU = "#e8eef7", "#93a4bd", "#2ee6a8", "#5aa9ff"

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")

parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Segoe UI, Arial, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="{BG}"/>',
         f'<ellipse cx="980" cy="90" rx="420" ry="240" fill="#12233f"/>',
         f'<ellipse cx="120" cy="60" rx="300" ry="180" fill="#0e2b26"/>']

def text(x, y, s, size=28, fill=TXT, weight="400", anchor="start"):
    parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{esc(s)}</text>')

def card(x, y, w, h, r=18):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{CARD}" stroke="{LINE}"/>')

def pill(x, y, label, active=False):
    w = 26 + len(label) * 15
    fill = "#0e2b26" if active else CARD
    stroke = GRN if active else LINE
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="52" rx="14" fill="{fill}" stroke="{stroke}"/>')
    text(x + w/2, y + 34, label, 24, GRN if active else TXT, "600", "middle")
    return x + w

def bar(x, y, w, frac, color):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="16" rx="8" fill="#1a2740"/>')
    parts.append(f'<rect x="{x}" y="{y}" width="{max(12, w*frac):.0f}" height="16" rx="8" fill="{color}"/>')

# Encabezado
parts.append(f'<rect x="70" y="60" width="150" height="40" rx="20" fill="none" stroke="{GRN}"/>')
text(145, 88, "PRODUCTO", 20, GRN, "700", "middle")
text(70, 175, "EQG", 84, GRN, "800")
text(70, 245, "Edge Quantum Guard", 64, TXT, "800")
text(70, 300, "Coloca la carga donde el hardware duele menos", 30, MUT)
text(70, 340, "según calibración — y mide si esa decisión aporta.", 30, MUT)
text(70, 392, "Versión 0.2.0 · Arturo Salvador Balderas Hernández · ORCID 0009-0002-9090-8778", 23, MUT)

# Flujo
text(70, 465, "Flujo", 36, TXT, "700")
x = 70
for i, label in enumerate(["Calibración", "Layout EQG", "Ejecutar", "Score", "Veredicto"]):
    x = pill(x, 490, label, active=(i == 1))
    if i < 4:
        text(x + 14, 525, ">", 26, MUT)
        x += 48
card(70, 575, 515, 110)
text(100, 622, "Operación", 26, TXT, "700")
text(100, 658, "Un layout de baja fricción. Un job.", 24, MUT)
card(615, 575, 515, 110)
text(645, 622, "Validación", 26, TXT, "700")
text(645, 658, "EQG vs Qiskit L3 en el mismo lote.", 24, MUT)

# Evidencia QPU
text(70, 765, "Evidencia · ibm_kingston · QPU real", 36, TXT, "700")
text(70, 808, "Circuito genérico 16 qubits en malla 2x4 · 4096 shots · 2026-12-13", 24, MUT)
rows = [
    ("Layout malla EQG", "12/12 controles", 1.00, GRN),
    ("Qiskit nivel 3", "0/12 controles", 0.04, BLU),
    ("Layout camino EQG", "0/8 controles", 0.04, "#f0b35e"),
]
y = 845
for label, val, frac, color in rows:
    text(70, y + 16, label, 25, TXT)
    bar(390, y, 560, frac, color)
    text(980, y + 16, val, 25, TXT, "600")
    y += 55

stats = [("337–338", "CZ malla"), ("345–358", "CZ Qiskit L3"),
         ("0.289", "error rel. EQG"), ("0.337", "error rel. Qiskit")]
x = 70
for big, small in stats:
    card(x, 1030, 255, 120)
    text(x + 28, 1095, big, 42, GRN, "800")
    text(x + 28, 1132, small, 21, MUT)
    x += 275
text(70, 1200, "Tres jobs independientes. La forma del layout tiene que ser la forma del circuito:", 24, MUT)
text(70, 1238, "camino pierde, malla gana. En CPU con backends falsos (N=8 y N=12, 200,000 shots", 24, MUT)
text(70, 1276, "por celda) empata o gana por poco a Qiskit L3 — eso no es hardware ni PASS.", 24, MUT)

# API real
text(70, 1345, "API", 36, TXT, "700")
card(70, 1370, 1060, 0 + 0)  # placeholder removed below
parts.pop()
api = [
    "from eqg import select_layout, run, validate, score",
    "from eqg.friccion_total import MeshLayoutSearch, select_layout_exhaustive",
    "layout, costo = search.anneal(edges, inicial, iterations=150000)",
]
parts.append(f'<rect x="70" y="1370" width="1060" height="105" rx="18" fill="{CARD}" stroke="{LINE}"/>')
for i, line in enumerate(api):
    parts.append(f'<text x="100" y="{1408 + i*32}" font-size="23" fill="{TXT}" font-family="Consolas, monospace">{esc(line)}</text>')

parts.append("</svg>")
out = pathlib.Path(__file__).parent / "eqg-flow.svg"
out.write_text("\n".join(parts))
print("SVG generado:", out, out.stat().st_size, "bytes")
