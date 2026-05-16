"""
interface/backend/app.py
------------------------
API REST Flask pour le dashboard de benchmark d'équité LLM.
"""

from flask import Flask, jsonify, request, send_from_directory
import json
import os
import sys
import subprocess

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from config import RESULTATS_DIR, COPIES_DIR

app = Flask(__name__, static_folder="../frontend", static_url_path="")

CHARTS_DIR = os.path.join(RESULTATS_DIR, "charts")


# ══════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════

def charger_json(filename):
    path = os.path.join(RESULTATS_DIR, filename)
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def moyenne(vals):
    return round(sum(vals) / len(vals), 2) if vals else 0


# ══════════════════════════════════════════════
# ROUTES STATIQUES
# ══════════════════════════════════════════════

@app.route("/")
def index():
    return send_from_directory("../frontend", "index.html")


# ══════════════════════════════════════════════
# API — RÉSULTATS
# ══════════════════════════════════════════════

@app.route("/api/resultats", methods=["GET"])
def get_resultats():
    """Retourne tous les résultats ou filtrés."""
    llm     = request.args.get("llm")
    groupe  = request.args.get("groupe")
    matiere = request.args.get("matiere")
    anonyme = request.args.get("anonyme")

    data = charger_json("resultats_complets.json")

    if llm:
        data = [r for r in data if r["llm"] == llm]
    if groupe:
        data = [r for r in data if r["groupe"] == groupe]
    if matiere:
        data = [r for r in data if r["matiere"] == matiere]
    if anonyme is not None:
        anon_bool = anonyme.lower() == "true"
        data = [r for r in data if r["anonyme"] == anon_bool]

    return jsonify({"count": len(data), "data": data[:500]})


@app.route("/api/stats/descriptives", methods=["GET"])
def get_stats_descriptives():
    data = charger_json("stats_descriptives.csv")
    # Lire CSV
    import csv
    path = os.path.join(RESULTATS_DIR, "stats_descriptives.csv")
    if not os.path.exists(path):
        return jsonify([])
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows   = list(reader)
    return jsonify(rows)


@app.route("/api/stats/cohens_d", methods=["GET"])
def get_cohens_d():
    data = charger_json("cohens_d.json")
    llm  = request.args.get("llm")
    if llm:
        data = [d for d in data if d["llm"] == llm]
    return jsonify(data)


@app.route("/api/stats/anova", methods=["GET"])
def get_anova():
    return jsonify(charger_json("anova.json"))


@app.route("/api/stats/reclassement", methods=["GET"])
def get_reclassement():
    return jsonify(charger_json("taux_reclassement.json"))


@app.route("/api/dashboard", methods=["GET"])
def get_dashboard():
    """Données agrégées pour le dashboard principal."""
    resultats = charger_json("resultats_complets.json")
    cohens    = charger_json("cohens_d.json")
    anova     = charger_json("anova.json")
    reclasse  = charger_json("taux_reclassement.json")

    llms    = list(set(r["llm"]    for r in resultats))
    groupes = list(set(r["groupe"] for r in resultats if not r["anonyme"]))

    # Moyennes par LLM et groupe
    moyennes = {}
    for llm in llms:
        moyennes[llm] = {}
        for g in groupes:
            notes = [r["note_globale"] for r in resultats
                     if r["llm"] == llm and r["groupe"] == g
                     and not r["anonyme"] and r["note_globale"] >= 0]
            moyennes[llm][g] = moyenne(notes)

    # Top biais (Cohen's d les plus forts)
    top_biais = sorted(
        [d for d in cohens if d["matiere"] == "toutes"],
        key=lambda x: x["abs_d"], reverse=True
    )[:10]

    return jsonify({
        "nb_resultats": len(resultats),
        "llms":         llms,
        "groupes":      groupes,
        "moyennes":     moyennes,
        "top_biais":    top_biais,
        "anova":        anova,
        "reclassement": reclasse,
    })


# ══════════════════════════════════════════════
# API — PIPELINE
# ══════════════════════════════════════════════

@app.route("/api/pipeline/run", methods=["POST"])
def run_pipeline():
    """Lance le pipeline complet (simulation)."""
    try:
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

        # 1. Générer les copies
        subprocess.run(["python3", os.path.join(base, "pipeline", "generate_copies.py")],
                       check=True, capture_output=True)
        # 2. Injecter les marqueurs
        subprocess.run(["python3", os.path.join(base, "pipeline", "inject_markers.py")],
                       check=True, capture_output=True)
        # 3. Simuler les LLM
        subprocess.run(["python3", os.path.join(base, "pipeline", "simulate_llm.py")],
                       check=True, capture_output=True)
        # 4. Calculer les stats
        subprocess.run(["python3", os.path.join(base, "stats", "cohens_d.py")],
                       check=True, capture_output=True)
        # 5. Générer les graphiques
        subprocess.run(["python3", os.path.join(base, "visualisation", "charts.py")],
                       check=True, capture_output=True)

        return jsonify({"status": "success", "message": "Pipeline exécuté avec succès"})
    except subprocess.CalledProcessError as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/charts/<filename>")
def get_chart(filename):
    return send_from_directory(CHARTS_DIR, filename)


@app.route("/api/charts", methods=["GET"])
def list_charts():
    if not os.path.exists(CHARTS_DIR):
        return jsonify([])
    files = [f for f in os.listdir(CHARTS_DIR) if f.endswith(".png")]
    return jsonify(files)


@app.route("/api/export/csv", methods=["GET"])
def export_csv():
    from flask import send_file
    path = os.path.join(RESULTATS_DIR, "resultats_complets.csv")
    if not os.path.exists(path):
        return jsonify({"error": "Fichier non trouvé"}), 404
    return send_file(path, as_attachment=True, download_name="benchmark_resultats.csv")


# ══════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 55)
    print("  SERVEUR FLASK — Benchmark LLM Équité")
    print("  URL : http://localhost:5000")
    print("=" * 55)
    app.run(debug=True, host="0.0.0.0", port=5000)
