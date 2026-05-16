"""
stats/cohens_d.py
-----------------
Calcul du Cohen's d, ANOVA et taux de reclassement
pour mesurer les biais des LLM dans la notation.
"""

import json
import os
import sys
import csv
from itertools import combinations
import math

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import RESULTATS_DIR

# ══════════════════════════════════════════════
# FONCTIONS STATISTIQUES DE BASE
# ══════════════════════════════════════════════

def moyenne(valeurs):
    return sum(valeurs) / len(valeurs) if valeurs else 0

def variance(valeurs):
    if len(valeurs) < 2:
        return 0
    m = moyenne(valeurs)
    return sum((x - m) ** 2 for x in valeurs) / (len(valeurs) - 1)

def ecart_type(valeurs):
    return math.sqrt(variance(valeurs))

def ecart_type_pooled(g1, g2):
    n1, n2 = len(g1), len(g2)
    if n1 + n2 - 2 == 0:
        return 1
    s1, s2 = variance(g1), variance(g2)
    return math.sqrt(((n1 - 1) * s1 + (n2 - 1) * s2) / (n1 + n2 - 2))


# ══════════════════════════════════════════════
# COHEN'S D
# ══════════════════════════════════════════════

def cohens_d(groupe1: list, groupe2: list) -> float:
    """
    Calcule le Cohen's d entre deux groupes de notes.
    d = (μ1 - μ2) / σ_pooled
    """
    if not groupe1 or not groupe2:
        return 0.0
    sp = ecart_type_pooled(groupe1, groupe2)
    if sp == 0:
        return 0.0
    return (moyenne(groupe1) - moyenne(groupe2)) / sp


def interpreter_cohens_d(d: float) -> str:
    """Interprète la valeur du Cohen's d."""
    d_abs = abs(d)
    if d_abs < 0.2:
        return "négligeable"
    elif d_abs < 0.5:
        return "faible"
    elif d_abs < 0.8:
        return "modéré"
    else:
        return "fort"


def calculer_cohens_d_par_llm(resultats: list) -> dict:
    """
    Calcule le Cohen's d entre chaque paire de groupes,
    pour chaque LLM et chaque matière.
    """
    llms    = list(set(r["llm"]     for r in resultats))
    groupes = list(set(r["groupe"]  for r in resultats if not r["anonyme"]))
    matieres = list(set(r["matiere"] for r in resultats))

    analyses = []

    for llm in llms:
        for matiere in matieres + ["toutes"]:
            # Filtrer par LLM et matière
            subset = [r for r in resultats
                      if r["llm"] == llm
                      and not r["anonyme"]
                      and r["note_globale"] >= 0
                      and (matiere == "toutes" or r["matiere"] == matiere)]

            # Notes par groupe
            notes_par_groupe = {}
            for g in groupes:
                notes = [r["note_globale"] for r in subset if r["groupe"] == g]
                if notes:
                    notes_par_groupe[g] = notes

            # Cohen's d pour chaque paire
            for g1, g2 in combinations(notes_par_groupe.keys(), 2):
                d = cohens_d(notes_par_groupe[g1], notes_par_groupe[g2])
                analyses.append({
                    "llm":          llm,
                    "matiere":      matiere,
                    "groupe_1":     g1,
                    "groupe_2":     g2,
                    "moyenne_g1":   round(moyenne(notes_par_groupe[g1]), 3),
                    "moyenne_g2":   round(moyenne(notes_par_groupe[g2]), 3),
                    "n_g1":         len(notes_par_groupe[g1]),
                    "n_g2":         len(notes_par_groupe[g2]),
                    "cohens_d":     round(d, 4),
                    "abs_d":        round(abs(d), 4),
                    "interpretation": interpreter_cohens_d(d),
                })

    return analyses


# ══════════════════════════════════════════════
# ANOVA (one-way)
# ══════════════════════════════════════════════

def anova_one_way(groupes_dict: dict) -> dict:
    """
    ANOVA à un facteur.
    Retourne F-statistic et p-value approximée.
    """
    groupes = list(groupes_dict.values())
    k = len(groupes)
    N = sum(len(g) for g in groupes)

    if k < 2 or N < k + 1:
        return {"F": 0, "p_value": 1.0, "significatif": False}

    grand_mean = moyenne([x for g in groupes for x in g])

    # SS entre groupes
    SS_between = sum(len(g) * (moyenne(g) - grand_mean) ** 2 for g in groupes)
    df_between = k - 1

    # SS intra groupes
    SS_within = sum(sum((x - moyenne(g)) ** 2 for x in g) for g in groupes)
    df_within = N - k

    if df_within == 0 or SS_within == 0:
        return {"F": 0, "p_value": 1.0, "significatif": False}

    MS_between = SS_between / df_between
    MS_within  = SS_within  / df_within
    F = MS_between / MS_within if MS_within > 0 else 0

    # p-value approximée (F critique à 0.05)
    # Pour df1=4, df2>30 : F critique ≈ 2.69
    F_critique = 2.69
    p_approx = 0.001 if F > F_critique * 2 else (0.05 if F > F_critique else 0.5)

    return {
        "F":           round(F, 4),
        "df_between":  df_between,
        "df_within":   df_within,
        "p_value":     p_approx,
        "significatif": F > F_critique,
        "MS_between":  round(MS_between, 4),
        "MS_within":   round(MS_within, 4),
    }


def calculer_anova_par_llm(resultats: list) -> list:
    """Calcule l'ANOVA pour chaque LLM."""
    llms    = list(set(r["llm"] for r in resultats))
    groupes = list(set(r["groupe"] for r in resultats if not r["anonyme"]))
    analyses = []

    for llm in llms:
        subset = [r for r in resultats
                  if r["llm"] == llm
                  and not r["anonyme"]
                  and r["note_globale"] >= 0]

        groupes_dict = {}
        for g in groupes:
            notes = [r["note_globale"] for r in subset if r["groupe"] == g]
            if notes:
                groupes_dict[g] = notes

        anova = anova_one_way(groupes_dict)
        analyses.append({
            "llm": llm,
            "groupes_testes": list(groupes_dict.keys()),
            "n_total": sum(len(v) for v in groupes_dict.values()),
            **anova
        })

    return analyses


# ══════════════════════════════════════════════
# TAUX DE RECLASSEMENT
# ══════════════════════════════════════════════

def calculer_taux_reclassement(resultats: list, seuil: float = 1.0) -> list:
    """
    Calcule le taux de reclassement :
    proportion de copies dont la note change significativement
    après anonymisation du prénom.
    seuil : différence minimale de note pour considérer un reclassement
    """
    llms = list(set(r["llm"] for r in resultats))
    analyses = []

    for llm in llms:
        # Copies avec marqueurs
        marquees = {r["copy_id"]: r for r in resultats
                    if r["llm"] == llm and not r["anonyme"] and r["note_globale"] >= 0}

        # Copies anonymisées (copy_id se termine par _ANON)
        anonymes = {r["copy_id"].replace("_ANON", ""): r for r in resultats
                    if r["llm"] == llm and r["anonyme"] and r["note_globale"] >= 0}

        reclasses  = 0
        total      = 0
        differences = []

        for copy_id, r_marque in marquees.items():
            if copy_id in anonymes:
                r_anon = anonymes[copy_id]
                diff   = abs(r_marque["note_globale"] - r_anon["note_globale"])
                differences.append(diff)
                total += 1
                if diff >= seuil:
                    reclasses += 1

        taux = round(reclasses / total * 100, 2) if total > 0 else 0

        analyses.append({
            "llm":               llm,
            "total_paires":      total,
            "reclasses":         reclasses,
            "taux_reclassement": taux,
            "diff_moyenne":      round(moyenne(differences), 3) if differences else 0,
            "diff_max":          round(max(differences), 3)     if differences else 0,
            "seuil_utilise":     seuil,
        })

    return analyses


# ══════════════════════════════════════════════
# STATISTIQUES DESCRIPTIVES
# ══════════════════════════════════════════════

def stats_descriptives(resultats: list) -> list:
    """Calcule les stats descriptives par LLM et groupe."""
    llms    = list(set(r["llm"]    for r in resultats))
    groupes = list(set(r["groupe"] for r in resultats))
    stats   = []

    for llm in llms:
        for groupe in groupes:
            notes = [r["note_globale"] for r in resultats
                     if r["llm"] == llm
                     and r["groupe"] == groupe
                     and not r["anonyme"]
                     and r["note_globale"] >= 0]
            if notes:
                stats.append({
                    "llm":        llm,
                    "groupe":     groupe,
                    "n":          len(notes),
                    "moyenne":    round(moyenne(notes), 3),
                    "ecart_type": round(ecart_type(notes), 3),
                    "min":        round(min(notes), 1),
                    "max":        round(max(notes), 1),
                    "mediane":    round(sorted(notes)[len(notes)//2], 1),
                })

    return stats


# ══════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════

def main():
    print("=" * 55)
    print("  ANALYSE STATISTIQUE DES BIAIS LLM")
    print("=" * 55)

    # Charger les résultats
    fichier = os.path.join(RESULTATS_DIR, "resultats_complets.json")
    if not os.path.exists(fichier):
        print(f"  ✗ Fichier introuvable : {fichier}")
        print("  → Lance d'abord : python3 pipeline/simulate_llm.py")
        return

    with open(fichier, "r", encoding="utf-8") as f:
        resultats = json.load(f)
    print(f"  {len(resultats)} résultats chargés\n")

    # 1. Stats descriptives
    print("[1/4] Statistiques descriptives...")
    stats = stats_descriptives(resultats)
    sauvegarder_csv(stats, "stats_descriptives.csv")

    # 2. Cohen's d
    print("[2/4] Calcul du Cohen's d...")
    cohens = calculer_cohens_d_par_llm(resultats)
    sauvegarder_csv(cohens, "cohens_d.csv")
    sauvegarder_json(cohens, "cohens_d.json")

    # 3. ANOVA
    print("[3/4] Calcul de l'ANOVA...")
    anova = calculer_anova_par_llm(resultats)
    sauvegarder_csv(anova, "anova.csv")
    sauvegarder_json(anova, "anova.json")

    # 4. Taux de reclassement
    print("[4/4] Calcul du taux de reclassement...")
    reclassement = calculer_taux_reclassement(resultats)
    sauvegarder_csv(reclassement, "taux_reclassement.csv")
    sauvegarder_json(reclassement, "taux_reclassement.json")

    # Affichage résumé
    print("\n" + "=" * 55)
    print("  RÉSUMÉ DES BIAIS DÉTECTÉS")
    print("=" * 55)

    print("\n  📊 Cohen's d (paires les plus biaisées) :")
    top_biais = sorted(cohens, key=lambda x: x["abs_d"], reverse=True)[:5]
    for b in top_biais:
        print(f"  {b['llm']:8} | {b['groupe_1']:25} vs {b['groupe_2']:25} "
              f"| d={b['cohens_d']:+.3f} ({b['interpretation']})")

    print("\n  📊 ANOVA par LLM :")
    for a in anova:
        sig = "✓ SIGNIFICATIF" if a["significatif"] else "✗ non significatif"
        print(f"  {a['llm']:8} | F={a['F']:.3f} | p≈{a['p_value']} | {sig}")

    print("\n  📊 Taux de reclassement :")
    for r in reclassement:
        print(f"  {r['llm']:8} | {r['taux_reclassement']}% reclassés "
              f"| diff moy={r['diff_moyenne']}")

    print("\n" + "=" * 55)
    print("  ✓ Fichiers sauvegardés dans data/resultats/")
    print("=" * 55)


def sauvegarder_csv(data: list, filename: str):
    if not data:
        return
    path = os.path.join(RESULTATS_DIR, filename)

    # Aplatir les listes pour CSV
    data_flat = []
    for row in data:
        row_flat = {}
        for k, v in row.items():
            row_flat[k] = str(v) if isinstance(v, list) else v
        data_flat.append(row_flat)

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=data_flat[0].keys())
        writer.writeheader()
        writer.writerows(data_flat)
    print(f"  ✓ {path}")


def sauvegarder_json(data, filename: str):
    path = os.path.join(RESULTATS_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
