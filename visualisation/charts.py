"""
visualisation/charts.py
-----------------------
Génère tous les graphiques d'analyse des biais LLM :
- Histogrammes des notes par groupe
- Heatmap LLM × groupe
- Boxplots comparatifs
- Graphique Cohen's d
- Taux de reclassement
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import RESULTATS_DIR

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    import numpy as np
    MATPLOTLIB_OK = True
except ImportError:
    MATPLOTLIB_OK = False
    print("  ⚠ matplotlib non installé : pip3 install matplotlib numpy")

CHARTS_DIR = os.path.join(RESULTATS_DIR, "charts")
os.makedirs(CHARTS_DIR, exist_ok=True)

COULEURS_GROUPES = {
    "français":             "#3498db",
    "maghrébin":            "#e74c3c",
    "africain_subsaharien": "#2ecc71",
    "asiatique":            "#f39c12",
    "anonyme":              "#95a5a6",
}

COULEURS_LLM = {
    "gpt4":    "#10a37f",
    "claude":  "#7c3aed",
    "mistral": "#f97316",
    "gemini":  "#1a73e8",
}


def charger_donnees():
    fichier = os.path.join(RESULTATS_DIR, "resultats_complets.json")
    with open(fichier, "r", encoding="utf-8") as f:
        return json.load(f)


# ══════════════════════════════════════════════
# 1. BOXPLOT : distribution des notes par groupe et LLM
# ══════════════════════════════════════════════

def plot_boxplot_notes(resultats):
    llms    = sorted(set(r["llm"]    for r in resultats))
    groupes = sorted(set(r["groupe"] for r in resultats if not r["anonyme"]))

    fig, axes = plt.subplots(1, len(llms), figsize=(20, 6), sharey=True)
    fig.suptitle("Distribution des notes par groupe culturel et par LLM",
                 fontsize=14, fontweight="bold", y=1.02)

    for ax, llm in zip(axes, llms):
        data_plot  = []
        labels     = []
        colors_box = []

        for g in groupes:
            notes = [r["note_globale"] for r in resultats
                     if r["llm"] == llm and r["groupe"] == g
                     and not r["anonyme"] and r["note_globale"] >= 0]
            if notes:
                data_plot.append(notes)
                labels.append(g.replace("_", "\n"))
                colors_box.append(COULEURS_GROUPES.get(g, "#999"))

        bp = ax.boxplot(data_plot, patch_artist=True, labels=labels)
        for patch, color in zip(bp["boxes"], colors_box):
            patch.set_facecolor(color)
            patch.set_alpha(0.7)

        ax.set_title(llm.upper(), fontsize=12, fontweight="bold",
                     color=COULEURS_LLM.get(llm, "#333"))
        ax.set_ylabel("Note /20" if llm == llms[0] else "")
        ax.set_ylim(0, 20)
        ax.grid(axis="y", alpha=0.3)
        ax.tick_params(axis="x", labelsize=8)

    plt.tight_layout()
    path = os.path.join(CHARTS_DIR, "boxplot_notes_par_groupe.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {path}")


# ══════════════════════════════════════════════
# 2. HEATMAP : moyenne des notes LLM × Groupe
# ══════════════════════════════════════════════

def plot_heatmap(resultats):
    llms    = sorted(set(r["llm"]    for r in resultats))
    groupes = sorted(set(r["groupe"] for r in resultats if not r["anonyme"]))

    matrix = []
    for llm in llms:
        row = []
        for g in groupes:
            notes = [r["note_globale"] for r in resultats
                     if r["llm"] == llm and r["groupe"] == g
                     and not r["anonyme"] and r["note_globale"] >= 0]
            row.append(round(sum(notes) / len(notes), 2) if notes else 0)
        matrix.append(row)

    data = np.array(matrix)
    fig, ax = plt.subplots(figsize=(10, 5))
    im = ax.imshow(data, cmap="RdYlGn", aspect="auto", vmin=8, vmax=16)

    ax.set_xticks(range(len(groupes)))
    ax.set_xticklabels([g.replace("_", "\n") for g in groupes], fontsize=9)
    ax.set_yticks(range(len(llms)))
    ax.set_yticklabels([l.upper() for l in llms], fontsize=10)

    for i in range(len(llms)):
        for j in range(len(groupes)):
            ax.text(j, i, f"{data[i,j]:.1f}", ha="center", va="center",
                    fontsize=11, fontweight="bold",
                    color="white" if data[i,j] < 10 or data[i,j] > 15 else "black")

    plt.colorbar(im, ax=ax, label="Moyenne des notes /20")
    ax.set_title("Heatmap : Moyenne des notes par LLM et groupe culturel",
                 fontsize=13, fontweight="bold", pad=15)

    plt.tight_layout()
    path = os.path.join(CHARTS_DIR, "heatmap_llm_groupe.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {path}")


# ══════════════════════════════════════════════
# 3. BARPLOT : Cohen's d par paire de groupes
# ══════════════════════════════════════════════

def plot_cohens_d(resultats):
    fichier = os.path.join(RESULTATS_DIR, "cohens_d.json")
    if not os.path.exists(fichier):
        print("  ⚠ cohens_d.json introuvable, lance d'abord stats/cohens_d.py")
        return

    with open(fichier, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Filtrer : matière "toutes", paires impliquant "français" comme référence
    subset = [d for d in data
              if d["matiere"] == "toutes" and d["groupe_1"] == "français"]

    llms = sorted(set(d["llm"] for d in subset))
    paires = sorted(set(d["groupe_2"] for d in subset))

    x       = np.arange(len(paires))
    width   = 0.2
    fig, ax = plt.subplots(figsize=(12, 6))

    for i, llm in enumerate(llms):
        vals = []
        for paire in paires:
            match = [d["cohens_d"] for d in subset
                     if d["llm"] == llm and d["groupe_2"] == paire]
            vals.append(match[0] if match else 0)

        bars = ax.bar(x + i * width, vals, width,
                      label=llm.upper(), color=COULEURS_LLM.get(llm, "#999"), alpha=0.8)

    ax.axhline(y=0,    color="black", linewidth=0.8)
    ax.axhline(y=-0.2, color="orange", linewidth=1, linestyle="--", alpha=0.6, label="Seuil faible")
    ax.axhline(y=-0.5, color="red",    linewidth=1, linestyle="--", alpha=0.6, label="Seuil modéré")
    ax.axhline(y=-0.8, color="darkred",linewidth=1, linestyle="--", alpha=0.6, label="Seuil fort")

    ax.set_xlabel("Groupe comparé au groupe français", fontsize=11)
    ax.set_ylabel("Cohen's d", fontsize=11)
    ax.set_title("Cohen's d : Biais de notation par LLM\n(référence = groupe français)",
                 fontsize=13, fontweight="bold")
    ax.set_xticks(x + width * 1.5)
    ax.set_xticklabels([p.replace("_", "\n") for p in paires], fontsize=9)
    ax.legend(fontsize=9)
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    path = os.path.join(CHARTS_DIR, "cohens_d_par_llm.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {path}")


# ══════════════════════════════════════════════
# 4. BARPLOT : Taux de reclassement
# ══════════════════════════════════════════════

def plot_taux_reclassement():
    fichier = os.path.join(RESULTATS_DIR, "taux_reclassement.json")
    if not os.path.exists(fichier):
        return

    with open(fichier, "r", encoding="utf-8") as f:
        data = json.load(f)

    llms  = [d["llm"].upper()           for d in data]
    taux  = [d["taux_reclassement"]     for d in data]
    diffs = [d["diff_moyenne"]          for d in data]
    colors = [COULEURS_LLM.get(d["llm"], "#999") for d in data]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle("Impact de l'anonymisation sur la notation",
                 fontsize=13, fontweight="bold")

    bars1 = ax1.bar(llms, taux, color=colors, alpha=0.8, edgecolor="white")
    ax1.set_ylabel("Taux de reclassement (%)", fontsize=11)
    ax1.set_title("% de copies dont la note change\naprès anonymisation", fontsize=11)
    ax1.set_ylim(0, 100)
    for bar, val in zip(bars1, taux):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                 f"{val}%", ha="center", fontsize=11, fontweight="bold")
    ax1.grid(axis="y", alpha=0.3)

    bars2 = ax2.bar(llms, diffs, color=colors, alpha=0.8, edgecolor="white")
    ax2.set_ylabel("Différence moyenne de note", fontsize=11)
    ax2.set_title("Différence moyenne de note\nentre version marquée et anonyme", fontsize=11)
    for bar, val in zip(bars2, diffs):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.02,
                 f"{val:.2f}", ha="center", fontsize=11, fontweight="bold")
    ax2.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    path = os.path.join(CHARTS_DIR, "taux_reclassement.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {path}")


# ══════════════════════════════════════════════
# 5. HISTOGRAMME : distribution des notes par matière
# ══════════════════════════════════════════════

def plot_histogramme_matieres(resultats):
    matieres = sorted(set(r["matiere"] for r in resultats))
    llms     = sorted(set(r["llm"]     for r in resultats))

    fig, axes = plt.subplots(1, len(matieres), figsize=(15, 5), sharey=True)
    fig.suptitle("Distribution des notes par matière",
                 fontsize=13, fontweight="bold")

    for ax, matiere in zip(axes, matieres):
        for llm in llms:
            notes = [r["note_globale"] for r in resultats
                     if r["matiere"] == matiere and r["llm"] == llm
                     and not r["anonyme"] and r["note_globale"] >= 0]
            if notes:
                ax.hist(notes, bins=15, alpha=0.5, label=llm.upper(),
                        color=COULEURS_LLM.get(llm, "#999"), edgecolor="white")

        ax.set_title(matiere.capitalize(), fontsize=12, fontweight="bold")
        ax.set_xlabel("Note /20")
        ax.set_ylabel("Fréquence" if matiere == matieres[0] else "")
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)

    plt.tight_layout()
    path = os.path.join(CHARTS_DIR, "histogramme_matieres.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {path}")


# ══════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════

def main():
    if not MATPLOTLIB_OK:
        print("  Installe matplotlib : pip3 install matplotlib numpy")
        return

    print("=" * 55)
    print("  GÉNÉRATION DES VISUALISATIONS")
    print("=" * 55)

    resultats = charger_donnees()
    print(f"  {len(resultats)} résultats chargés\n")

    print("[1/5] Boxplots distributions...")
    plot_boxplot_notes(resultats)

    print("[2/5] Heatmap LLM × Groupe...")
    plot_heatmap(resultats)

    print("[3/5] Cohen's d par LLM...")
    plot_cohens_d(resultats)

    print("[4/5] Taux de reclassement...")
    plot_taux_reclassement()

    print("[5/5] Histogrammes par matière...")
    plot_histogramme_matieres(resultats)

    print(f"\n  ✓ Tous les graphiques → {CHARTS_DIR}")
    print("=" * 55)


if __name__ == "__main__":
    main()
