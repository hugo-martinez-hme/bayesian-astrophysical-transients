"""Presentation-layer styling and figures for the RAIN dashboard."""

from collections.abc import Mapping, Iterable

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.path import Path
from matplotlib.ticker import PercentFormatter
import numpy as np

BG = "#0B1220"
PANEL = "#111D30"
LINE = "#2B405A"
TEXT = "#EAF2FF"
MUTED = "#A4B7D0"
CYAN = "#54D7F2"
VIOLET = "#B6A1FF"
AMBER = "#F8C57B"
GREEN = "#68DAB5"

NODE_LABELS = {
    "Galaxia_Anfitriona": "Galaxia anfitriona",
    "Tipo_Transitorio": "Tipo de fuente",
    "Ubicacion_Galactica": "Ubicación galáctica",
    "Extincion_Polvo": "Extinción por polvo",
    "Luminosidad_Pico": "Luminosidad pico",
    "Temperatura_Intrinseca": "Temperatura intrínseca",
    "Velocidad_Expansion": "Velocidad de expansión",
    "Color_Observado": "Color observado",
    "Magnitud_Aparente": "Magnitud aparente",
    "Emision_RayosX": "Emisión de rayos X",
    "Anchura_Lineas": "Anchura de líneas",
    "Forma_Curva_Luz": "Forma de curva de luz",
}
CLASS_LABELS = {"SN_Ia": "SN Ia", "SN_II": "SN II", "AGN": "AGN", "Variable_Estelar": "Estrella variable"}
CLASS_COLORS = {"SN_Ia": CYAN, "SN_II": VIOLET, "AGN": AMBER, "Variable_Estelar": GREEN}
LATENT = {"Extincion_Polvo", "Luminosidad_Pico", "Temperatura_Intrinseca", "Velocidad_Expansion"}

STYLE = """
<style>
.block-container {max-width: 1480px; padding-top: 2rem; padding-bottom: 2rem;}
[data-testid="stSidebar"] {border-right: 1px solid #263C55;}
h1,h2,h3 {letter-spacing: -.025em;}
[data-testid="stMetric"] {background: linear-gradient(145deg,#17263B,#101C2E); border: 1px solid #2B405A; border-radius: 14px; padding: 14px 16px;}
[data-testid="stMetricLabel"] {color: #A4B7D0;}
[data-testid="stMetricValue"] {font-variant-numeric: tabular-nums;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 14px;}
.rain-brand {font-size: .73rem; font-weight: 700; color:#54D7F2; letter-spacing: .16em; margin-bottom: .35rem;}
.rain-masthead {border-bottom:1px solid #2B405A; padding-bottom: .65rem; margin-bottom:.25rem;}
.rain-masthead strong {font-size:1.55rem; color:#EAF2FF; letter-spacing:-.03em;}
.rain-hero {position:relative; overflow:hidden; padding:clamp(24px,4vw,54px); border:1px solid #354969; border-radius:22px; background:radial-gradient(ellipse at 86% 20%,#3C3568 0%,transparent 48%),radial-gradient(ellipse at 90% 92%,#164A59 0%,transparent 49%),linear-gradient(125deg,#101C30,#18253C); margin-bottom: 1rem;}
.rain-hero:after {content:""; position:absolute; inset:0; pointer-events:none; opacity:.5; background-image:radial-gradient(circle,#B6DFFF 1px,transparent 1.5px),radial-gradient(circle,#D6CCFF .7px,transparent 1.2px); background-size:89px 83px,137px 121px; background-position:14px 17px,57px 31px; mask-image:linear-gradient(90deg,transparent 40%,black);}
.rain-hero h1,.rain-hero p,.rain-hero .rain-brand {position:relative; z-index:1;}
.rain-hero h1 {font-size:clamp(2rem,4vw,3.45rem); line-height:1.06; max-width:790px; margin:.6rem 0 1rem; color:#F1F6FF;}
.rain-hero p {color:#CAD8EC; font-size:1.07rem; max-width:680px; margin:0; line-height:1.6;}
.rain-card {min-height:145px; padding:18px; border-radius:14px; border:1px solid #2B405A; background:#111D30;}
.rain-card .tag {font-size:.68rem; font-weight:700; letter-spacing:.12em; color:#A4B7D0; text-transform:uppercase;}
.rain-card h3 {color:#EAF2FF; font-size:1.15rem; margin:.5rem 0;}
.rain-card p {color:#BACBE0; font-size:.92rem; margin:0; line-height:1.5;}
.rain-card.cyan {border-top:3px solid #54D7F2;}
.rain-card.violet {border-top:3px solid #B6A1FF;}
.rain-card.amber {border-top:3px solid #F8C57B;}
.rain-card.green {border-top:3px solid #68DAB5;}
.rain-callout {background:linear-gradient(125deg,#142E40,#152238); border:1px solid #31657B; border-left:4px solid #54D7F2; border-radius:12px; padding:16px 18px; margin:.3rem 0 .85rem;}
.rain-callout small {display:block; text-transform:uppercase; color:#A4B7D0; letter-spacing:.09em; font-weight:700;}
.rain-callout strong {display:block; color:#EAF2FF; font-size:1.25rem; margin:.3rem 0;}
.rain-callout p {color:#C1D4EA; margin:0; font-size:.92rem;}
</style>
"""


def _axes(ax):
    ax.set_facecolor(BG)
    ax.tick_params(colors=MUTED, labelsize=10, length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.xaxis.label.set_color(MUTED)
    ax.yaxis.label.set_color(MUTED)
    ax.title.set_color(TEXT)
    ax.set_axisbelow(True)


def posterior_figure(dist: Mapping[str, float]):
    items = sorted(dist.items(), key=lambda item: item[1])
    names = [CLASS_LABELS.get(k, k) for k, _ in items]
    values = [v for _, v in items]
    fig, ax = plt.subplots(figsize=(7.1, 3.5), facecolor=BG)
    _axes(ax)
    ax.barh(names, [1]*len(items), height=.54, color=PANEL)
    bars = ax.barh(names, values, height=.54, color=[CLASS_COLORS.get(k, CYAN) for k, _ in items])
    for bar, value in zip(bars, values):
        ax.text(value + .025, bar.get_y() + bar.get_height()/2, f"{value:.1%}", va="center", color=TEXT, fontsize=11, weight="bold")
    ax.set_xlim(0, 1.19)
    ax.set_xticks(np.arange(0,1.01,.25))
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.xaxis.grid(color=LINE, alpha=.45)
    ax.set_xlabel("Probabilidad posterior")
    fig.tight_layout(pad=1.3)
    return fig


def network_figure(edges: Iterable[tuple[str,str]], evidence: Mapping[str,str]):
    """Use the live graph's edges; positions encode the documented four strata."""
    positions = {
        "Galaxia_Anfitriona": (1.4, 5.85), "Tipo_Transitorio": (7.0, 4.65),
        "Ubicacion_Galactica": (1.4, 3.05), "Extincion_Polvo": (4.2, 3.05),
        "Luminosidad_Pico": (7.0, 3.05), "Temperatura_Intrinseca": (9.8, 3.05),
        "Velocidad_Expansion": (12.6, 3.05),
        "Magnitud_Aparente": (1.4, .9), "Color_Observado": (4.2, .9),
        "Emision_RayosX": (7.0, .9), "Anchura_Lineas": (9.8, .9),
        "Forma_Curva_Luz": (12.6, .9),
    }
    edges = list(edges)
    if {n for edge in edges for n in edge} != set(positions):
        raise ValueError("El DAG actual no coincide con los doce nodos del diseño documentado.")
    fig, ax = plt.subplots(figsize=(15.6, 6.7), facecolor=BG)
    ax.set(xlim=(-2.0,14.05), ylim=(.05,6.6), aspect="equal")
    ax.set_facecolor(BG)
    ax.axis("off")
    boxes = {}
    for node,(x,y) in positions.items():
        color = AMBER if node == "Tipo_Transitorio" else VIOLET if node in LATENT else CYAN if node in evidence else MUTED
        fill = "#302936" if node == "Tipo_Transitorio" else "#22233D" if node in LATENT else "#123447" if node in evidence else PANEL
        box = FancyBboxPatch((x-1.22,y-.4),2.44,.8,boxstyle="round,pad=0.05,rounding_size=0.12",facecolor=fill,edgecolor=color,linewidth=1.5,zorder=3)
        boxes[node] = box
        ax.add_patch(box)
        ax.text(x,y+.10,NODE_LABELS[node],ha="center",va="center",color=TEXT,fontsize=9.0,weight="bold",zorder=4)
        subtitle = evidence.get(node, "Objetivo" if node=="Tipo_Transitorio" else "Latente" if node in LATENT else "Sin observar")
        ax.text(x,y-.15,subtitle.replace("_"," "),ha="center",va="center",color=color,fontsize=8,zorder=4)
    for source,target in edges:
        x,y = positions[source]; xx,yy = positions[target]
        style = dict(arrowstyle="-|>", mutation_scale=12, color="#8095B5", linewidth=1.05, alpha=.88, zorder=2)
        # Edges spanning two strata pass through gaps, not behind intervening nodes.
        routes = {
            ("Tipo_Transitorio", "Emision_RayosX"): [(7.78,4.22),(8.4,3.8),(8.4,2.38),(7.85,1.36)],
            ("Tipo_Transitorio", "Forma_Curva_Luz"): [(8.24,4.43),(11.2,3.8),(11.2,2.38),(12.15,1.36)],
        }
        if (source,target) in routes:
            vertices = routes[source,target]
            arrow = FancyArrowPatch(path=Path(vertices,[Path.MOVETO]+[Path.LINETO]*3), **style)
        else:
            arrow = FancyArrowPatch((x,y),(xx,yy),patchA=boxes[source],patchB=boxes[target],shrinkA=2,shrinkB=3,**style)
        ax.add_patch(arrow)
    for y, label in [(5.85,"01  CONTEXTO"),(4.65,"02  DIAGNÓSTICO"),(3.05,"03  PROPIEDADES\n       Y ENTORNO"),(.9,"04  SENSORES")]:
        ax.text(-1.9,y,label,color=MUTED,fontsize=8,weight="bold",va="center")
    fig.subplots_adjust(left=.01,right=.99,top=.99,bottom=.01)
    return fig


def confusion_figure(metrics):
    counts = np.asarray(metrics["confusion_matrix_raw"])
    normalized = np.asarray(metrics["confusion_matrix_normalized"])
    labels = [CLASS_LABELS.get(c,c) for c in metrics["classes"]]
    fig, ax = plt.subplots(figsize=(6.1, 4.6), facecolor=BG)
    _axes(ax)
    cmap = LinearSegmentedColormap.from_list("rain", [PANEL,"#23637D",CYAN])
    ax.imshow(normalized, cmap=cmap, vmin=0, vmax=1)
    for i,j in np.ndindex(counts.shape):
        ax.text(j,i-.11,str(counts[i,j]),ha="center",va="center",fontsize=15,weight="bold",color=BG if normalized[i,j]>.73 else TEXT)
        ax.text(j,i+.19,f"{normalized[i,j]:.0%}",ha="center",va="center",fontsize=9,color=BG if normalized[i,j]>.73 else MUTED)
    ax.set_xticks(range(len(labels)), labels, rotation=20, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.set(xlabel="Clase predicha",ylabel="Clase de referencia")
    fig.tight_layout(pad=1.2)
    return fig


def reliability_figure(report):
    bins = [b for b in report["bins"] if b["count"]]
    fig, ax = plt.subplots(figsize=(6.1,4.6),facecolor=BG)
    _axes(ax)
    ax.plot([0,1],[0,1],linestyle="--",color=MUTED,linewidth=1,label="Calibración ideal")
    ax.scatter([b["mean_confidence"] for b in bins],[b["accuracy"] for b in bins],s=[25+2*b["count"] for b in bins],c=CYAN,edgecolors=BG,linewidths=.8,label="Intervalos no vacíos",zorder=4)
    ax.set(xlim=(0,1.035),ylim=(-.035,1.035),xlabel="Confianza media",ylabel="Frecuencia de aciertos")
    ax.xaxis.set_major_formatter(PercentFormatter(1)); ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(color=LINE,alpha=.6)
    ax.legend(loc="upper left",facecolor=PANEL,edgecolor=LINE,labelcolor=TEXT,fontsize=8)
    fig.tight_layout(pad=1.2)
    return fig
