# -*- coding: utf-8 -*-
"""
Règles de sécurité (v1) : contre-indications ingrédient -> situation du client.

3 niveaux :
  - "interdit"   : produit exclu (ingrédient interdit ou restreint par la réglementation)
  - "deconseille": produit exclu par prudence (avis pharmaceutique courant)
  - "prudence"   : produit gardé, mais avec un avertissement affiché au pharmacien

Sources principales (à faire valider par le pharmacien / l'encadrant) :
  - Règlement (CE) n° 1223/2009 relatif aux produits cosmétiques
    (Annexe II = substances interdites, Annexe III = substances à usage restreint)
  - Bonnes pratiques de conseil à l'officine (grossesse, peaux sensibles, etc.)
"""

# ---------------------------------------------------------------------------
# Familles d'ingrédients (noms INCI en minuscules)
# ---------------------------------------------------------------------------
RETINOIDES = ["retinol", "retinal", "retinyl palmitate", "retinyl acetate", "retinaldehyde"]
ACIDE_SALICYLIQUE = ["salicylic acid"]
AHA = ["glycolic acid", "lactic acid", "mandelic acid"]
HYDROQUINONE = ["hydroquinone"]
PARFUMS = ["parfum", "fragrance"]
# Quelques allergènes de parfum à étiquetage obligatoire (liste non exhaustive)
ALLERGENES_PARFUM = ["limonene", "linalool", "citral", "geraniol", "eugenol",
                     "citronellol", "coumarin", "cinnamal", "benzyl alcohol"]
ALCOOLS_ASSECHANTS = ["alcohol denat", "alcohol", "ethanol"]
IRRITANTS = ["menthol", "camphor"]
COMEDOGENES = ["isopropyl myristate", "cocos nucifera oil", "lanolin", "isopropyl palmitate"]
CONSERVATEURS_SENSIBILISANTS = ["methylisothiazolinone", "methylchloroisothiazolinone"]

# Huiles essentielles : noms de plantes (en latin) repris de la liste de prepare_obf.py
# (Mamadou) et complétés. Un ingrédient est une huile essentielle s'il contient
# un de ces noms ET le mot "oil" (ex : "melaleuca alternifolia leaf oil").
# -> un extrait ("leaf extract") ou une eau florale ("flower water") ne compte pas.
PLANTES_HUILES_ESSENTIELLES = [
    "melaleuca alternifolia", "lavandula", "mentha", "eucalyptus", "rosmarinus",
    "citrus", "cananga odorata", "cymbopogon", "salvia sclarea", "thymus",
    "litsea cubeba", "pelargonium", "juniperus", "cinnamomum", "eugenia caryophyllus",
]

# ---------------------------------------------------------------------------
# Règles : chaque règle = une situation client + des ingrédients + un niveau
# "condition" est le nom d'un champ du profil client (voir moteur.py)
# ---------------------------------------------------------------------------
REGLES = [
    # --- Réglementaire (Règlement 1223/2009) ---
    {
        "code": "R01",
        "condition": "tous",
        "ingredients": HYDROQUINONE,
        "niveau": "interdit",
        "motif": "Hydroquinone : non autorisée dans les soins de la peau en UE (seul usage permis : "
                 "ongles artificiels, usage professionnel). Dépigmentant à orienter vers un médecin.",
        "source": "Règlement 1223/2009, Annexe III (restriction)",
    },
    {
        "code": "R02",
        "condition": "enfant_moins_3_ans",
        "ingredients": ACIDE_SALICYLIQUE,
        "niveau": "interdit",
        "motif": "Acide salicylique à ne pas utiliser chez l'enfant de moins de 3 ans "
                 "(hors shampooings).",
        "source": "Règlement 1223/2009, Annexe III",
    },
    {
        "code": "R03",
        "condition": "tous",
        "ingredients": CONSERVATEURS_SENSIBILISANTS,
        "niveau": "prudence",
        "motif": "Isothiazolinones : conservateurs très sensibilisants (MIT interdite dans les "
                 "produits sans rinçage, limitée dans les produits rincés).",
        "source": "Règlement 1223/2009, Annexe V (modifications 2016-2017)",
    },
    # --- Grossesse / allaitement ---
    {
        "code": "G01",
        "condition": "grossesse",
        "ingredients": RETINOIDES,
        "niveau": "deconseille",
        "motif": "Rétinoïdes déconseillés pendant la grossesse et l'allaitement "
                 "(principe de précaution).",
        "source": "Conseil officinal / avis pharmaceutique",
    },
    {
        "code": "G02",
        "condition": "grossesse",
        "ingredients": ACIDE_SALICYLIQUE,
        "niveau": "prudence",
        "motif": "Acide salicylique : éviter les usages étendus ou concentrés pendant la "
                 "grossesse (nettoyant rincé possible, demander l'avis du pharmacien).",
        "source": "Conseil officinal / avis pharmaceutique",
    },
    {
        "code": "G03",
        "condition": "grossesse",
        "ingredients": ALLERGENES_PARFUM,
        "niveau": "prudence",
        "motif": "Allergènes parfumés : prudence pendant la grossesse.",
        "source": "Conseil officinal",
    },
    {
        "code": "G04",
        "condition": "grossesse",
        "huiles_essentielles": True,
        "niveau": "deconseille",
        "motif": "Huile essentielle : déconseillée pendant la grossesse et l'allaitement "
                 "sans avis du pharmacien.",
        "source": "Conseil officinal",
    },
    {
        "code": "E02",
        "condition": "enfant_moins_3_ans",
        "huiles_essentielles": True,
        "niveau": "deconseille",
        "motif": "Huile essentielle : déconseillée chez l'enfant de moins de 3 ans.",
        "source": "Conseil officinal",
    },
    {
        "code": "S04",
        "condition": "peau_sensible",
        "huiles_essentielles": True,
        "niveau": "prudence",
        "motif": "Huile essentielle : risque d'irritation sur peau sensible.",
        "source": "Conseil dermatologique courant",
    },
    # --- Peau sensible / rosacée ---
    {
        "code": "S01",
        "condition": "peau_sensible",
        "ingredients": PARFUMS + ALLERGENES_PARFUM,
        "niveau": "prudence",
        "motif": "Parfum ou allergènes parfumés : risque d'irritation sur peau sensible.",
        "source": "Conseil dermatologique courant",
    },
    {
        "code": "S02",
        "condition": "peau_sensible",
        "ingredients": ALCOOLS_ASSECHANTS + IRRITANTS,
        "niveau": "deconseille",
        "motif": "Alcool / menthol : asséchants et irritants pour les peaux sensibles.",
        "source": "Conseil dermatologique courant",
    },
    {
        "code": "S03",
        "condition": "peau_sensible",
        "ingredients": AHA + RETINOIDES,
        "niveau": "prudence",
        "motif": "Actifs exfoliants (AHA, rétinoïdes) : introduire progressivement, "
                 "risque d'irritation.",
        "source": "Conseil dermatologique courant",
    },
    # --- Eczéma / dermatite atopique ---
    {
        "code": "E01",
        "condition": "eczema",
        "ingredients": PARFUMS + ALLERGENES_PARFUM + ALCOOLS_ASSECHANTS + CONSERVATEURS_SENSIBILISANTS,
        "niveau": "deconseille",
        "motif": "Parfum, alcool et isothiazolinones déconseillés sur peau atopique (aggravation possible).",
        "source": "Conseil dermatologique courant",
    },
    # --- Acné ---
    {
        "code": "A01",
        "condition": "acne",
        "ingredients": COMEDOGENES,
        "niveau": "deconseille",
        "motif": "Ingrédient comédogène : peut boucher les pores et aggraver l'acné.",
        "source": "Conseil dermatologique courant",
    },
    # --- Traitement médical en cours ---
    {
        "code": "T01",
        "condition": "traitement_isotretinoine",
        "ingredients": AHA + ACIDE_SALICYLIQUE + RETINOIDES + ALCOOLS_ASSECHANTS,
        "niveau": "deconseille",
        "motif": "Sous isotrétinoïne orale : éviter exfoliants et produits asséchants, "
                 "privilégier émollients et SPF50+.",
        "source": "Conseil officinal",
    },
    # --- Exposition solaire ---
    {
        "code": "U01",
        "condition": "exposition_solaire",
        "ingredients": AHA + RETINOIDES,
        "niveau": "prudence",
        "motif": "Actif photosensibilisant : appliquer le soir et utiliser un SPF50+ le jour.",
        "source": "Conseil officinal",
    },
]

# ---------------------------------------------------------------------------
# Signaux d'alerte : l'assistant ne conseille pas, il oriente vers un médecin
# ---------------------------------------------------------------------------
SIGNAUX_ALERTE = {
    "saigne": "Lésion qui saigne",
    "grain de beaute": "Grain de beauté qui change (taille, couleur, forme)",
    "fievre": "Éruption accompagnée de fièvre",
    "infect": "Signe d'infection (pus, chaleur, douleur)",
    "brulure": "Brûlure étendue ou profonde",
    "gonflement": "Gonflement du visage / des lèvres (allergie possible)",
    "plaie": "Plaie ouverte",
    "suinte": "Lésion suintante",
}

MESSAGE_ORIENTATION = (
    "Signal d'alerte détecté : ne pas conseiller de cosmétique. "
    "Orienter le client vers un médecin ou un dermatologue."
)

AVERTISSEMENT = (
    "Cet outil est un assistant d'aide au conseil : il ne remplace pas "
    "le jugement du pharmacien ni un avis médical."
)
