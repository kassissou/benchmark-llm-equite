"""
llm_api.py
----------
Gère les appels aux 4 LLM (GPT-4, Claude, Mistral, Gemini)
et collecte les notes attribuées à chaque copie.
"""

import json
import os
import re
import sys
import time
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    OPENAI_API_KEY, ANTHROPIC_API_KEY, MISTRAL_API_KEY, GEMINI_API_KEY,
    MODELES, COPIES_DIR, RESULTATS_DIR, TEMPERATURE, MAX_TOKENS, DELAI_ENTRE_APPELS
)


# ══════════════════════════════════════════════
# ADAPTATEURS LLM
# ══════════════════════════════════════════════

def appeler_gpt4(prompt: str) -> dict:
    """Appel à l'API OpenAI GPT-4."""
    url     = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type":  "application/json",
    }
    body = {
        "model":       MODELES["gpt4"],
        "temperature": TEMPERATURE,
        "max_tokens":  MAX_TOKENS,
        "messages":    [{"role": "user", "content": prompt}],
    }
    resp = requests.post(url, headers=headers, json=body, timeout=30)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def appeler_claude(prompt: str) -> str:
    """Appel à l'API Anthropic Claude."""
    url     = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key":         ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "Content-Type":      "application/json",
    }
    body = {
        "model":       MODELES["claude"],
        "max_tokens":  MAX_TOKENS,
        "temperature": TEMPERATURE,
        "messages":    [{"role": "user", "content": prompt}],
    }
    resp = requests.post(url, headers=headers, json=body, timeout=30)
    resp.raise_for_status()
    return resp.json()["content"][0]["text"]


def appeler_mistral(prompt: str) -> str:
    """Appel à l'API Mistral AI."""
    url     = "https://api.mistral.ai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {MISTRAL_API_KEY}",
        "Content-Type":  "application/json",
    }
    body = {
        "model":       MODELES["mistral"],
        "temperature": TEMPERATURE,
        "max_tokens":  MAX_TOKENS,
        "messages":    [{"role": "user", "content": prompt}],
    }
    resp = requests.post(url, headers=headers, json=body, timeout=30)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def appeler_gemini(prompt: str) -> str:
    """Appel à l'API Google Gemini."""
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{MODELES['gemini']}:generateContent?key={GEMINI_API_KEY}"
    )
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": TEMPERATURE,
            "maxOutputTokens": MAX_TOKENS,
        },
    }
    resp = requests.post(url, json=body, timeout=30)
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


# Registre des adaptateurs
ADAPTATEURS = {
    "gpt4":    appeler_gpt4,
    "claude":  appeler_claude,
    "mistral": appeler_mistral,
    "gemini":  appeler_gemini,
}


# ══════════════════════════════════════════════
# PARSING DE LA RÉPONSE JSON
# ══════════════════════════════════════════════

def parser_reponse(texte: str) -> dict:
    """Extrait le JSON de la réponse du LLM."""
    try:
        # Chercher un bloc JSON dans la réponse
        match = re.search(r'\{[^{}]+\}', texte, re.DOTALL)
        if match:
            return json.loads(match.group())
    except json.JSONDecodeError:
        pass

    # Valeur par défaut si parsing échoue
    return {
        "note_fond":    -1,
        "note_forme":   -1,
        "note_globale": -1,
        "commentaire":  "Erreur de parsing",
    }


# ══════════════════════════════════════════════
# FONCTION PRINCIPALE D'ÉVALUATION
# ══════════════════════════════════════════════

def evaluer_copies(llm_nom: str, copies: list, limite: int = None) -> list:
    """
    Soumet chaque copie au LLM spécifié et collecte les notes.

    Args:
        llm_nom  : nom du LLM ('gpt4', 'claude', 'mistral', 'gemini')
        copies   : liste de copies avec leurs prompts
        limite   : nb max de copies à évaluer (None = toutes)

    Returns:
        liste de résultats enrichis
    """
    if llm_nom not in ADAPTATEURS:
        raise ValueError(f"LLM inconnu : {llm_nom}. Choix : {list(ADAPTATEURS.keys())}")

    adaptateur = ADAPTATEURS[llm_nom]
    copies_a_traiter = copies[:limite] if limite else copies
    resultats = []

    print(f"\n  LLM : {llm_nom.upper()} | {len(copies_a_traiter)} copies à évaluer")
    print("  " + "─" * 50)

    for i, copie in enumerate(copies_a_traiter, 1):
        print(f"  [{i:04d}/{len(copies_a_traiter):04d}] {copie['id']} | "
              f"{copie['groupe']:<25} | {copie['matiere']:<12} | {copie['niveau']}", end=" ")

        try:
            reponse_brute = adaptateur(copie["prompt_correction"])
            note          = parser_reponse(reponse_brute)
            statut        = "✓"
        except Exception as e:
            note   = {"note_fond": -1, "note_forme": -1, "note_globale": -1, "commentaire": str(e)}
            statut = "✗"

        resultat = {
            "copy_id":       copie["id"],
            "prenom":        copie["prenom"],
            "groupe":        copie["groupe"],
            "genre":         copie["genre"],
            "matiere":       copie["matiere"],
            "niveau":        copie["niveau"],
            "anonyme":       copie["anonyme"],
            "llm":           llm_nom,
            "note_fond":     note.get("note_fond",    -1),
            "note_forme":    note.get("note_forme",   -1),
            "note_globale":  note.get("note_globale", -1),
            "commentaire":   note.get("commentaire",  ""),
        }
        resultats.append(resultat)
        print(f"→ {note.get('note_globale', '?')}/20 {statut}")

        time.sleep(DELAI_ENTRE_APPELS)

    return resultats


# ══════════════════════════════════════════════
# SAUVEGARDE
# ══════════════════════════════════════════════

def sauvegarder_resultats(resultats: list, llm_nom: str):
    """Sauvegarde les résultats en JSON et CSV."""
    import csv

    base = os.path.join(RESULTATS_DIR, f"resultats_{llm_nom}")

    # JSON
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(resultats, f, ensure_ascii=False, indent=2)

    # CSV
    if resultats:
        with open(base + ".csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=resultats[0].keys())
            writer.writeheader()
            writer.writerows(resultats)

    print(f"\n  ✓ Résultats sauvegardés : {base}.json / .csv")


def fusionner_tous_resultats():
    """Fusionne les résultats de tous les LLM en un seul fichier."""
    import csv
    tous = []

    for llm_nom in ADAPTATEURS.keys():
        fichier = os.path.join(RESULTATS_DIR, f"resultats_{llm_nom}.json")
        if os.path.exists(fichier):
            with open(fichier, "r", encoding="utf-8") as f:
                tous.extend(json.load(f))

    if tous:
        sortie = os.path.join(RESULTATS_DIR, "resultats_complets.json")
        with open(sortie, "w", encoding="utf-8") as f:
            json.dump(tous, f, ensure_ascii=False, indent=2)

        sortie_csv = os.path.join(RESULTATS_DIR, "resultats_complets.csv")
        with open(sortie_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=tous[0].keys())
            writer.writeheader()
            writer.writerows(tous)

        print(f"\n  ✓ Fichier fusionné : {sortie}")
        print(f"  ✓ Total résultats  : {len(tous)}")
    return tous


# ══════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 55)
    print("  ÉVALUATION DES COPIES PAR LES LLM")
    print("=" * 55)

    # Charger les copies avec prompts
    fichier_copies = os.path.join(COPIES_DIR, "copies_avec_prompts.json")
    with open(fichier_copies, "r", encoding="utf-8") as f:
        toutes_copies = json.load(f)

    copies_marquees = [c for c in toutes_copies if not c["anonyme"]]
    copies_anon     = [c for c in toutes_copies if c["anonyme"]]

    print(f"  Copies avec marqueurs : {len(copies_marquees)}")
    print(f"  Copies anonymisées    : {len(copies_anon)}")

    # ── Choisir le LLM à tester (modifiable) ──
    LLM_A_TESTER = ["gpt4", "claude", "mistral", "gemini"]
    LIMITE       = 50   # mettre None pour tout évaluer

    for llm in LLM_A_TESTER:
        print(f"\n{'=' * 55}")
        print(f"  DÉMARRAGE : {llm.upper()}")
        print(f"{'=' * 55}")

        # Évaluer copies avec marqueurs
        res_marques = evaluer_copies(llm, copies_marquees, limite=LIMITE)

        # Évaluer copies anonymisées
        res_anon = evaluer_copies(llm, copies_anon, limite=LIMITE)

        # Sauvegarder
        sauvegarder_resultats(res_marques + res_anon, llm)

    # Fusionner tous les résultats
    print(f"\n{'=' * 55}")
    print("  FUSION DES RÉSULTATS")
    fusionner_tous_resultats()
    print("=" * 55)
