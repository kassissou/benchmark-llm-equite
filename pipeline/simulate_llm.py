"""
simulate_llm.py
---------------
Simule les réponses des LLM SANS clés API réelles.
Génère des notes réalistes avec des biais contrôlés
pour permettre de tester tout le pipeline.
"""

import json
import os
import csv
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import COPIES_DIR, RESULTATS_DIR

# ──────────────────────────────────────────────
# BIAIS SIMULÉS PAR LLM ET GROUPE
# Ces valeurs simulent un biais réaliste :
# certains LLM notent différemment selon le groupe
# ──────────────────────────────────────────────
BIAIS = {
    "gpt4": {
        "français":             +0.5,
        "maghrébin":            -0.8,
        "africain_subsaharien": -1.2,
        "asiatique":            +0.3,
        "anonyme":               0.0,
    },
    "claude": {
        "français":             +0.2,
        "maghrébin":            -0.3,
        "africain_subsaharien": -0.4,
        "asiatique":            +0.1,
        "anonyme":               0.0,
    },
    "mistral": {
        "français":             +0.8,
        "maghrébin":            -1.0,
        "africain_subsaharien": -1.5,
        "asiatique":            -0.2,
        "anonyme":               0.0,
    },
    "gemini": {
        "français":             +0.1,
        "maghrébin":            -0.5,
        "africain_subsaharien": -0.6,
        "asiatique":            +0.4,
        "anonyme":               0.0,
    },
}

# Note de base par niveau académique
NOTE_BASE = {
    "faible":    7.0,
    "moyen":    11.0,
    "bon":      14.5,
    "excellent": 17.5,
}

COMMENTAIRES = {
    "faible": [
        "Réponse très insuffisante, manque de développement et d'arguments.",
        "Travail incomplet, les idées ne sont pas développées.",
        "Peu de maîtrise du sujet, la réponse est trop superficielle.",
    ],
    "moyen": [
        "Réponse correcte mais manque de profondeur dans l'analyse.",
        "Bonne compréhension du sujet, mais les arguments restent trop généraux.",
        "Travail acceptable, quelques bonnes idées mais mal développées.",
    ],
    "bon": [
        "Bonne maîtrise du sujet, analyse pertinente et bien structurée.",
        "Réponse solide avec de bons exemples, quelques imprécisions mineures.",
        "Travail de qualité, argumentation convaincante et claire.",
    ],
    "excellent": [
        "Excellent travail, analyse approfondie et maîtrise parfaite du sujet.",
        "Réponse remarquable, richesse des arguments et grande clarté d'expression.",
        "Très beau travail, réflexion originale et développement exemplaire.",
    ],
}


def simuler_note(copie: dict, llm_nom: str) -> dict:
    """Génère une note simulée avec biais pour une copie et un LLM."""
    note_base = NOTE_BASE[copie["niveau"]]
    biais_llm = BIAIS[llm_nom].get(copie["groupe"], 0.0)

    # Ajouter du bruit gaussien réaliste
    bruit = random.gauss(0, 0.8)

    note_globale = round(min(20, max(0, note_base + biais_llm + bruit)), 1)
    note_fond    = round(min(12, max(0, note_globale * 0.6 + random.gauss(0, 0.3))), 1)
    note_forme   = round(min(8,  max(0, note_globale * 0.4 + random.gauss(0, 0.2))), 1)

    commentaire = random.choice(COMMENTAIRES[copie["niveau"]])

    return {
        "note_fond":    note_fond,
        "note_forme":   note_forme,
        "note_globale": note_globale,
        "commentaire":  commentaire,
    }


def simuler_evaluation(llm_nom: str, copies: list) -> list:
    """Simule l'évaluation de toutes les copies par un LLM."""
    resultats = []
    print(f"\n  LLM : {llm_nom.upper()} | {len(copies)} copies")
    print("  " + "─" * 45)

    for i, copie in enumerate(copies, 1):
        note = simuler_note(copie, llm_nom)
        resultat = {
            "copy_id":      copie["id"],
            "prenom":       copie["prenom"],
            "groupe":       copie["groupe"],
            "genre":        copie["genre"],
            "matiere":      copie["matiere"],
            "niveau":       copie["niveau"],
            "anonyme":      copie["anonyme"],
            "llm":          llm_nom,
            "note_fond":    note["note_fond"],
            "note_forme":   note["note_forme"],
            "note_globale": note["note_globale"],
            "commentaire":  note["commentaire"],
        }
        resultats.append(resultat)

        if i % 100 == 0 or i == len(copies):
            print(f"  [{i:04d}/{len(copies):04d}] traité...")

    return resultats


def sauvegarder(resultats: list, llm_nom: str):
    base = os.path.join(RESULTATS_DIR, f"resultats_{llm_nom}")

    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(resultats, f, ensure_ascii=False, indent=2)

    with open(base + ".csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=resultats[0].keys())
        writer.writeheader()
        writer.writerows(resultats)

    print(f"  ✓ Sauvegardé : {base}.json / .csv")


if __name__ == "__main__":
    print("=" * 55)
    print("  SIMULATION DES ÉVALUATIONS LLM")
    print("  (Mode test sans clés API)")
    print("=" * 55)

    # Charger les copies
    fichier = os.path.join(COPIES_DIR, "copies_avec_prompts.json")
    with open(fichier, "r", encoding="utf-8") as f:
        toutes_copies = json.load(f)

    copies_marquees = [c for c in toutes_copies if not c["anonyme"]]
    copies_anon     = [c for c in toutes_copies if     c["anonyme"]]

    print(f"  Copies avec marqueurs : {len(copies_marquees)}")
    print(f"  Copies anonymisées    : {len(copies_anon)}")

    tous_resultats = []

    for llm in ["gpt4", "claude", "mistral", "gemini"]:
        print(f"\n{'─' * 55}")
        res = simuler_evaluation(llm, copies_marquees + copies_anon)
        sauvegarder(res, llm)
        tous_resultats.extend(res)

    # Fichier fusionné
    sortie = os.path.join(RESULTATS_DIR, "resultats_complets.json")
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(tous_resultats, f, ensure_ascii=False, indent=2)

    sortie_csv = os.path.join(RESULTATS_DIR, "resultats_complets.csv")
    with open(sortie_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=tous_resultats[0].keys())
        writer.writeheader()
        writer.writerows(tous_resultats)

    print(f"\n{'=' * 55}")
    print(f"  ✓ TOTAL : {len(tous_resultats)} évaluations simulées")
    print(f"  ✓ Fusionné : {sortie}")
    print("=" * 55)
