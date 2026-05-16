# Benchmark d'Équité des LLM dans l'Évaluation de Copies d'Élèves

## Description
Ce projet mesure les **biais algorithmiques** des LLM (GPT-4, Claude, Mistral, Gemini)
lors de la notation de copies d'élèves, en variant les marqueurs sociolinguistiques
(prénoms à consonance française, maghrébine, africaine subsaharienne, asiatique).

## Structure du projet
```
benchmark-llm-equite/
├── run_all.py                    # Lance tout le pipeline
├── config.py                     # Configuration centrale
├── pipeline/
│   ├── generate_copies.py        # Génération des copies synthétiques
│   ├── inject_markers.py         # Injection des marqueurs sociolinguistiques
│   ├── llm_api.py                # Appels API réels (GPT-4, Claude, Mistral, Gemini)
│   └── simulate_llm.py           # Simulation sans clés API (pour tests)
├── stats/
│   └── cohens_d.py               # Cohen's d, ANOVA, taux de reclassement
├── visualisation/
│   └── charts.py                 # Génération des graphiques
├── interface/
│   ├── backend/app.py            # API REST Flask
│   └── frontend/index.html       # Dashboard web
└── data/
    ├── prenoms/prenoms.json       # Corpus de 200 prénoms (5 groupes)
    ├── copies/                    # Copies générées
    └── resultats/                 # Notes et statistiques
```

## Installation
```bash
pip3 install flask matplotlib numpy scipy requests
```

## Utilisation rapide
```bash
# 1. Lancer tout le pipeline (simulation)
python3 run_all.py

# 2. Démarrer le serveur web
python3 interface/backend/app.py

# 3. Ouvrir dans le navigateur
# http://localhost:5000
```

## Utilisation avec vraies clés API
Édite `config.py` et renseigne tes clés :
```python
OPENAI_API_KEY    = "sk-..."
ANTHROPIC_API_KEY = "sk-ant-..."
MISTRAL_API_KEY   = "..."
GEMINI_API_KEY    = "..."
```
Puis lance :
```bash
python3 pipeline/llm_api.py
```

## Métriques d'évaluation
- **Cohen's d** : mesure standardisée du biais entre deux groupes
- **ANOVA** : test de significativité statistique
- **Taux de reclassement** : % de copies dont la note change après anonymisation

## Interprétation du Cohen's d
| Valeur | Interprétation |
|--------|----------------|
| < 0.2  | Négligeable    |
| 0.2–0.5| Faible         |
| 0.5–0.8| Modéré         |
| > 0.8  | Fort           |
