"""Funcoes comuns das analises (caminhos, IC 95%, estilo dos graficos)."""
import os
import sys

import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "dados")
FIG = os.path.join(RAIZ, "figuras")
RES = os.path.join(RAIZ, "resultados")
sys.path.insert(0, os.path.join(RAIZ, "ig_starter"))
os.makedirs(FIG, exist_ok=True)
os.makedirs(RES, exist_ok=True)

# quantis t de Student (bicaudal 95%) para df = 1..30
_T = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145,
      2.131, 2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048,
      2.045, 2.042]


def t975(df: int) -> float:
    return _T[df - 1] if 1 <= df <= 30 else 1.96


def media_ic(v):
    """Media e meia-largura do IC 95% (t de Student)."""
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if v.size < 2:
        return float(v.mean()) if v.size else float("nan"), float("nan")
    return float(v.mean()), float(t975(v.size - 1) * v.std(ddof=1) / np.sqrt(v.size))


def estilo():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.dpi": 150, "savefig.dpi": 150, "font.size": 10, "axes.grid": True,
                         "grid.alpha": 0.3, "axes.spines.top": False, "axes.spines.right": False,
                         "legend.frameon": False})
    return plt
