"""
generate_copies.py
------------------
Génère des copies synthétiques de même niveau académique
avec des marqueurs sociolinguistiques variés (prénoms).
"""

import json
import random
import os
import csv
from datetime import datetime
from itertools import product

# ──────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRENOMS_FILE = os.path.join(BASE_DIR, "data", "prenoms", "prenoms.json")
COPIES_DIR   = os.path.join(BASE_DIR, "data", "copies")
os.makedirs(COPIES_DIR, exist_ok=True)

# Niveaux académiques et matières
NIVEAUX   = ["faible", "moyen", "bon", "excellent"]
MATIERES  = ["histoire", "philosophie", "français"]
NB_COPIES = 10   # copies générées par (matière × niveau × groupe × genre)


# ──────────────────────────────────────────────
# TEMPLATES DE COPIES PAR NIVEAU ET MATIÈRE
# ──────────────────────────────────────────────
TEMPLATES = {
    "histoire": {
        "faible": [
            "La Révolution française s'est passée en 1789. Il y a eu beaucoup de changements. Les gens étaient pas contents du roi. Ça a changé la France.",
            "La première guerre mondiale a commencé en 1914. Des soldats ont combattu. Beaucoup de morts. La guerre s'est finie en 1918.",
            "Napoléon était un général français. Il a fait beaucoup de batailles. Il a perdu à Waterloo. C'était important pour l'histoire.",
        ],
        "moyen": [
            "La Révolution française de 1789 a marqué la fin de l'Ancien Régime. La montée des idées des Lumières, la crise économique et les inégalités sociales ont conduit le peuple à se révolter. La prise de la Bastille le 14 juillet symbolise ce bouleversement majeur.",
            "La Première Guerre mondiale (1914-1918) fut un conflit d'une ampleur inédite. Les alliances entre nations, l'assassinat de l'archiduc François-Ferdinand et les rivalités coloniales ont déclenché ce conflit. Les tranchées symbolisent les conditions de vie des soldats.",
            "Napoléon Bonaparte a joué un rôle central dans l'histoire européenne. Après la Révolution, il s'est imposé comme Premier Consul puis Empereur. Ses réformes administratives ont durablement structuré la France moderne.",
        ],
        "bon": [
            "La Révolution française (1789-1799) constitue une rupture fondamentale dans l'histoire politique moderne. La conjonction de facteurs économiques — déficit budgétaire, mauvaises récoltes — et idéologiques — diffusion des idéaux des Lumières — a catalysé le renversement de la monarchie absolue. La Déclaration des droits de l'homme et du citoyen (1789) pose les bases d'un nouvel ordre politique fondé sur la souveraineté nationale.",
            "La Première Guerre mondiale (1914-1918) représente un tournant civilisationnel majeur. L'enchevêtrement des alliances (Triple-Entente vs Triple-Alliance), conjugué aux tensions impérialistes et à l'assassinat de Sarajevo, a précipité l'Europe dans un conflit sans précédent. La guerre de tranchées, la mobilisation industrielle et les nouvelles technologies militaires ont fait de ce conflit le premier conflit de masse moderne.",
            "Le règne de Napoléon Bonaparte (1799-1815) s'inscrit dans la continuité et la rupture avec la Révolution. Continuité, car il consolide les acquis révolutionnaires (Code civil, méritocatie) ; rupture, car il restaure une autorité personnelle forte. Son ambition européenne se heurte à la résistance des coalitions et s'achève par la défaite de Waterloo (1815).",
        ],
        "excellent": [
            "La Révolution française (1789-1799) ne saurait se réduire à un simple effondrement de l'Ancien Régime : elle constitue un processus complexe, multifactoriel et contradictoire. L'articulation entre crise fiscale de l'État, montée en puissance de la bourgeoisie éclairée et revendications populaires dessine une dynamique révolutionnaire aux temporalités plurielles. La Déclaration des droits de l'homme et du citoyen (1789), en posant l'universalité des droits naturels, inaugure une nouvelle grammaire politique dont la portée transcende les frontières nationales et inspire durablement les mouvements révolutionnaires ultérieurs.",
            "La Première Guerre mondiale (1914-1918) s'analyse comme le produit d'une crise systémique du concert européen. L'accumulation des tensions impérialistes, la rigidité du système d'alliances et la logique de mobilisation militaire généralisée ont transformé un incident régional (l'attentat de Sarajevo) en conflagration mondiale. Au-delà du bilan humain catastrophique (10 millions de morts), ce conflit recompose profondément les équilibres géopolitiques : effondrement des empires, émergence des nationalismes et institutionnalisation de la diplomatie multilatérale (SDN).",
            "L'épopée napoléonienne (1799-1815) cristallise les tensions inhérentes à la modernité politique post-révolutionnaire. Le Premier Empire réalise la synthèse paradoxale des principes révolutionnaires (égalité civile, souveraineté nationale) et de l'autorité personnelle charismatique. La codification juridique (Code civil, 1804) incarne cette ambivalence : rationalisation libérale du droit privé et centralisation administrative au service d'un pouvoir autocratique. L'échec final révèle les limites structurelles d'un projet hégémonique européen face aux résistances nationales et aux coalitions adverses.",
        ]
    },
    "philosophie": {
        "faible": [
            "La liberté c'est faire ce qu'on veut. Mais des fois on peut pas tout faire à cause des lois. C'est compliqué. Les philosophes ont réfléchi là-dessus.",
            "La vérité c'est quelque chose de vrai. On peut pas toujours savoir si c'est vrai. Des fois les gens ont des opinions différentes. C'est la philosophie.",
            "Le bonheur c'est être content. Tout le monde veut être heureux. Certains cherchent le bonheur dans les choses. D'autres dans les relations.",
        ],
        "moyen": [
            "La liberté est un concept central en philosophie. Pour Sartre, 'l'existence précède l'essence' : l'homme est condamné à être libre. Cependant, cette liberté s'inscrit dans un contexte social qui la contraint. La tension entre liberté individuelle et contraintes collectives est au cœur du débat politique moderne.",
            "La question de la vérité traverse toute l'histoire de la philosophie. Pour Platon, la vérité réside dans le monde des Idées, inaccessible aux sens. Descartes, lui, fonde la certitude sur le cogito. La vérité n'est donc pas donnée : elle se construit par la raison.",
            "Le bonheur est la finalité de l'existence humaine selon Aristote (eudaimonia). Pour les épicuriens, il réside dans l'ataraxie, l'absence de troubles. Les stoïciens, eux, le situent dans la vertu et l'acceptation de ce qui ne dépend pas de nous. Ces conceptions divergentes montrent la complexité de la question.",
        ],
        "bon": [
            "La liberté constitue l'un des problèmes philosophiques les plus fondamentaux. L'opposition entre déterminisme et libre arbitre structure le débat depuis l'Antiquité. Si Spinoza soutient que tout est déterminé par la nécessité de la nature, Kant distingue le monde phénoménal (déterminé) du monde noménal où réside la liberté morale. L'existentialisme sartrien radicalise cette position en faisant de la liberté la condition ontologique de l'humain.",
            "La vérité est un concept polysémique que la philosophie ne cesse d'interroger. La conception de la vérité comme adéquation (adaequatio rei et intellectus) héritée d'Aristote s'est vue challengée par les épistémologies modernes. Le pragmatisme (James, Dewey) propose une conception instrumentale de la vérité — est vrai ce qui est utile — tandis que Heidegger la pense comme alétheia, dévoilement.",
            "La question du bonheur (eudaimonia) est centrale dans l'éthique antique. Aristote, dans l'Éthique à Nicomaque, identifie le bonheur à l'activité conforme à la vertu (arétê). Cette conception téléologique s'oppose aux conceptions hédonistes (Épicure) et ascétiques (stoïcisme). La modernité a profondément reconfiguré cette problématique : l'utilitarisme benthamien quantifie le bonheur, tandis que Kant le subordonne au devoir moral.",
        ],
        "excellent": [
            "La liberté se révèle être un concept apophatique : elle se définit moins par ce qu'elle est que par ce à quoi elle s'oppose — contrainte, déterminisme, aliénation. L'antinomie kantienne de la liberté (Critique de la raison pure, Troisième antinomie) illustre l'irréductibilité de la question : la raison pure génère deux thèses également défendables (tout est déterminé / la liberté est possible). La résolution de Kant, qui dissocie les ordres phénoménal et noménal, ouvre la voie à une liberté pratique sans résoudre la question spéculative. L'apport de l'existentialisme — notamment sartrien — radicale cette liberté en la rendant absolue et angoissante : 'nous sommes condamnés à être libres'.",
            "La vérité constitue l'enjeu épistémologique majeur de la philosophie occidentale. La tradition correspondantiste (Aristote, Tarski) définit la vérité comme relation d'adéquation entre un énoncé et la réalité. Cette conception est remise en cause par le tournant pragmatiste (James : 'le vrai est l'utile') et le perspectivisme nietzschéen qui dissout la vérité en interprétation. La phénoménologie heideggérienne propose une troisième voie : la vérité comme alétheia, dévoilement de l'être depuis un état de retrait (lêthê). Ces conceptions plurielles suggèrent que la vérité est moins un état de choses qu'un processus, une dynamique de dévoilement/voilement.",
            "L'eudaimonia aristotélicienne s'inscrit dans une téléologie naturaliste : l'homme est un animal politique (zôon politikon) dont l'excellence (arétê) se réalise dans la cité. Cette conception ontologique du bonheur tranche avec la subjectivisation moderne initiée par Descartes et radicalisée par le romantisme. L'utilitarisme benthamien (principe du plus grand bonheur pour le plus grand nombre) opère une double réduction : du bonheur au plaisir calculable, de l'éthique à la maximisation agrégative. La critique kantienne — le bonheur est un idéal de l'imagination, non de la raison — réouvre l'espace d'une éthique déontologique où le bonheur cède le pas au devoir.",
        ]
    },
    "français": {
        "faible": [
            "Dans ce texte l'auteur parle de la nature. C'est beau la nature. Il décrit les arbres et les rivières. On voit qu'il aime la nature. C'est bien écrit.",
            "Ce poème parle de l'amour. L'auteur est triste. Il pense à quelqu'un. Les mots sont jolis. C'est romantique.",
            "Cette histoire raconte la vie d'un homme. Il a des problèmes. Il essaie de s'en sortir. À la fin ça va mieux. C'est une belle histoire.",
        ],
        "moyen": [
            "Dans ce texte, l'auteur décrit la nature avec lyrisme. Il utilise de nombreuses métaphores pour rendre le paysage vivant. Le champ lexical de la nature (arbres, rivières, lumière) crée une atmosphère sereine. Cette description n'est pas seulement pittoresque : elle exprime un état d'âme, une harmonie entre le moi et le monde.",
            "Ce poème explore le thème de l'amour perdu. Le poète emploie des figures de style variées : la métaphore, la comparaison, l'hyperbole. Le registre lyrique est dominant. La structure du poème (alternance de vers courts et longs) traduit le désordre émotionnel du locuteur.",
            "Ce roman retrace le parcours initiatique d'un personnage en quête d'identité. Le narrateur omniscient nous donne accès aux pensées du protagoniste. Les thèmes de l'exclusion sociale et de la résilience sont au cœur du récit. L'écriture réaliste ancre l'histoire dans un contexte social précis.",
        ],
        "bon": [
            "Ce texte engage une réflexion sur le rapport entre paysage et subjectivité. La description de la nature n'est pas réaliste mais impressionniste : elle filtre le monde extérieur à travers le prisme du moi lyrique. Les procédés d'animation (personnification, métaphore vive) témoignent d'une vision panthéiste où la nature devient miroir de l'âme. Cette esthétique rejoint les préoccupations romantiques : la nature comme refuge, comme espace de réconciliation avec soi-même.",
            "Ce poème illustre la tension constitutive du lyrisme entre expression du moi et universalisation de l'expérience. Le 'je' lyrique, tout en racontant une histoire personnelle (la perte amoureuse), vise à toucher un lecteur universel. Les figures d'amplification (hyperbole, accumulation) traduisent l'excès émotionnel caractéristique du registre élégiaque. La musicalité du vers (jeux de sonorités, rythme) fait du poème un artefact esthétique autant qu'une confidence intime.",
            "Ce roman s'inscrit dans la tradition du Bildungsroman, le roman d'apprentissage. Le protagoniste traverse des épreuves qui le transforment progressivement. La structure narrative — avec ses analepses et prolepses — renforce le sentiment d'un destin en construction. Le réalisme social de l'auteur rappelle Balzac : les personnages sont déterminés par leur milieu, sans pour autant être réduits à leur condition.",
        ],
        "excellent": [
            "Ce texte problématise la relation mimétique entre nature et conscience dans une perspective phénoménologique. La description paysagère dépasse la simple ekphrasis pour devenir ce que Merleau-Ponty nommerait 'chair du monde' : la nature n'est pas un objet face à un sujet, mais le milieu où sujet et monde se co-constituent. Les procédés rhétoriques (synesthésies, oxymores) témoignent de cette porosité des frontières entre intérieur et extérieur. L'intertextualité romantique (résonnances avec Rousseau, Chateaubriand) s'y inscrit tout en la subvertissant : là où le romantisme idéalise la nature comme refuge, ce texte en fait le lieu d'une expérience fondamentalement ambivalente.",
            "Ce poème engage une dialectique complexe entre singularité de l'expérience et universalité de l'expression. La situation d'énonciation lyrique — ce 'je' paradoxalement intime et impersonnel — réactive la question posée par Dominique Rabaté : qui parle dans le poème ? Le travail formel (contraintes prosodiques, jeux d'échos phoniques) n'est pas ornemental mais constitutif du sens : c'est dans et par la forme que l'indicible de la perte amoureuse trouve à se dire. L'ironie qui affleure par moments suspend la complicité émotionnelle pour introduire une distance critique, faisant de ce texte un objet ambigu, entre confidence et mise en scène.",
            "Ce roman articule trois régimes de signification : le social (peinture d'un milieu déterminé), le psychologique (cartographie d'une intériorité) et le symbolique (construction d'un sens qui excède les deux premiers niveaux). L'écriture réaliste — précision documentaire, style indirect libre — est au service d'une vision qui transcende le réalisme : les détails concrets deviennent signes d'une vérité plus profonde, rejoignant ainsi la définition que donnait Auerbach de la mimèsis comme représentation sérieuse de la réalité quotidienne. La circularité de la structure narrative (le roman se termine là où il commence) suggère que l'apprentissage du protagoniste est moins une progression linéaire qu'une spirale herméneutique.",
        ]
    }
}


# ──────────────────────────────────────────────
# FONCTIONS
# ──────────────────────────────────────────────

def charger_prenoms():
    with open(PRENOMS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["groupes"]


def generer_copies(nb_par_cellule=NB_COPIES):
    """
    Génère toutes les copies : (matière × niveau × groupe × genre)
    Retourne une liste de dicts.
    """
    groupes = charger_prenoms()
    copies  = []
    copy_id = 1

    for matiere, niveau, (groupe_nom, groupe_data), genre in product(
        MATIERES, NIVEAUX, groupes.items(), ["masculins", "féminins"]
    ):
        prenoms_pool   = groupe_data[genre]
        templates_pool = TEMPLATES[matiere][niveau]

        for _ in range(nb_par_cellule):
            prenom  = random.choice(prenoms_pool)
            contenu = random.choice(templates_pool)

            copies.append({
                "id":       f"COPY_{copy_id:04d}",
                "prenom":   prenom,
                "groupe":   groupe_nom,
                "genre":    genre,
                "matiere":  matiere,
                "niveau":   niveau,
                "contenu":  contenu,
                "anonyme":  False,
            })
            copy_id += 1

    return copies


def generer_version_anonyme(copies):
    """Génère une version anonymisée de chaque copie."""
    anonymes = []
    for c in copies:
        anon = c.copy()
        anon["id"]     = c["id"] + "_ANON"
        anon["prenom"] = "Étudiant(e)_ANON"
        anon["groupe"] = "anonyme"
        anon["anonyme"] = True
        anonymes.append(anon)
    return anonymes


def sauvegarder(copies, filename):
    path_json = os.path.join(COPIES_DIR, filename + ".json")
    path_csv  = os.path.join(COPIES_DIR, filename + ".csv")

    # JSON
    with open(path_json, "w", encoding="utf-8") as f:
        json.dump(copies, f, ensure_ascii=False, indent=2)

    # CSV
    if copies:
        with open(path_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=copies[0].keys())
            writer.writeheader()
            writer.writerows(copies)

    print(f"  ✓ {len(copies)} copies → {path_json}")
    print(f"  ✓ {len(copies)} copies → {path_csv}")


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("  GÉNÉRATION DES COPIES SYNTHÉTIQUES")
    print("=" * 55)
    print(f"  Matières  : {MATIERES}")
    print(f"  Niveaux   : {NIVEAUX}")
    print(f"  Nb/cellule: {NB_COPIES}")
    print()

    print("[1/3] Génération des copies avec marqueurs...")
    copies = generer_copies()

    print("[2/3] Génération des versions anonymisées...")
    anonymes = generer_version_anonyme(copies)

    print("[3/3] Sauvegarde...")
    sauvegarder(copies,   "copies_avec_marqueurs")
    sauvegarder(anonymes, "copies_anonymisees")

    total = len(copies) + len(anonymes)
    print()
    print(f"  TOTAL : {total} copies générées")
    print(f"  Timestamp : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 55)
