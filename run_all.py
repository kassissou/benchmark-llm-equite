"""
run_all.py
----------
Lance tout le pipeline en une seule commande :
1. Génération des copies
2. Injection des marqueurs
3. Simulation LLM
4. Calcul des statistiques
5. Génération des graphiques
"""

import subprocess
import sys
import os
import time

BASE = os.path.dirname(os.path.abspath(__file__))
PY   = sys.executable

ETAPES = [
    ("Génération des copies",        os.path.join(BASE, "pipeline", "generate_copies.py")),
    ("Injection des marqueurs",       os.path.join(BASE, "pipeline", "inject_markers.py")),
    ("Simulation des LLM",           os.path.join(BASE, "pipeline", "simulate_llm.py")),
    ("Calcul des statistiques",      os.path.join(BASE, "stats",    "cohens_d.py")),
]

# Graphiques optionnels (nécessite matplotlib)
ETAPE_CHARTS = ("Génération des graphiques", os.path.join(BASE, "visualisation", "charts.py"))


def lancer_etape(nom, script):
    print(f"\n{'─'*55}")
    print(f"  ▶ {nom}")
    print(f"{'─'*55}")
    debut = time.time()
    result = subprocess.run([PY, script], capture_output=False)
    duree  = time.time() - debut
    if result.returncode == 0:
        print(f"  ✓ Terminé en {duree:.1f}s")
        return True
    else:
        print(f"  ✗ Erreur (code {result.returncode})")
        return False


if __name__ == "__main__":
    print("=" * 55)
    print("  BENCHMARK LLM ÉQUITÉ — Pipeline complet")
    print("=" * 55)
    debut_total = time.time()

    succes = 0
    for nom, script in ETAPES:
        if lancer_etape(nom, script):
            succes += 1
        else:
            print(f"\n  ⚠ Arrêt à l'étape : {nom}")
            break

    # Graphiques (optionnels)
    try:
        import matplotlib
        lancer_etape(*ETAPE_CHARTS)
        succes += 1
    except ImportError:
        print("\n  ⚠ matplotlib absent → graphiques ignorés")
        print("     Installe : pip3 install matplotlib numpy")

    duree_totale = time.time() - debut_total
    print(f"\n{'='*55}")
    print(f"  TERMINÉ — {succes} étapes en {duree_totale:.1f}s")
    print(f"  Résultats : data/resultats/")
    print(f"  Interface : python3 interface/backend/app.py")
    print(f"  Puis ouvre: http://localhost:5000")
    print("=" * 55)
