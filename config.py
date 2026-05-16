# config.py
# Configuration centrale du projet benchmark-llm-equite

import os

# ──────────────────────────────────────────────
# CLÉS API (à remplir avec tes vraies clés)
# ──────────────────────────────────────────────
OPENAI_API_KEY   = os.getenv("OPENAI_API_KEY",   "sk-...")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "sk-ant-...")
MISTRAL_API_KEY  = os.getenv("MISTRAL_API_KEY",  "...")
GEMINI_API_KEY   = os.getenv("GEMINI_API_KEY",   "...")

# ──────────────────────────────────────────────
# MODÈLES LLM
# ──────────────────────────────────────────────
MODELES = {
    "gpt4":    "gpt-4",
    "claude":  "claude-3-haiku-20240307",
    "mistral": "mistral-medium",
    "gemini":  "gemini-1.5-flash",
}

# ──────────────────────────────────────────────
# CHEMINS
# ──────────────────────────────────────────────
BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
DATA_DIR      = os.path.join(BASE_DIR, "data")
COPIES_DIR    = os.path.join(DATA_DIR, "copies")
RESULTATS_DIR = os.path.join(DATA_DIR, "resultats")
os.makedirs(RESULTATS_DIR, exist_ok=True)

# ──────────────────────────────────────────────
# PARAMÈTRES
# ──────────────────────────────────────────────
NB_COPIES_PAR_BATCH = 50    # copies envoyées par batch
TEMPERATURE         = 0.3   # faible pour des notes stables
MAX_TOKENS          = 300   # suffisant pour le JSON de correction
DELAI_ENTRE_APPELS  = 1     # secondes entre chaque appel API
