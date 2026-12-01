# -*- coding: utf-8 -*-
"""
Configuration du projet.
-> Quand le dataset fictif définitif arrive, il suffit d'adapter COLONNES
   (nom de colonne dans le CSV) sans toucher au reste du code.
"""

# Chemin du catalogue produits
CHEMIN_PRODUITS = "data/catalogue_obf.csv"   # généré par preparer_catalogue.py
# (data/produits_fictifs.csv = petit catalogue de test, utile pour la démo des règles)

# Correspondance : nom interne -> nom de la colonne dans le CSV
COLONNES = {
    "id": "id",
    "nom": "nom",
    "marque": "marque",
    "categorie": "categorie",
    "types_peau": "types_peau",      # ex : "grasse;mixte"
    "problemes": "problemes",        # ex : "acne;points noirs"
    "ingredients": "ingredients",    # liste INCI séparée par des virgules
    "description": "description",
    "source": "source",              # lien Open Beauty Facts (attribution ODbL)
    "date_maj": "date_maj",          # date de dernière mise à jour de la fiche
}

# Séparateurs utilisés dans le CSV
SEP_LISTE = ";"         # pour types_peau et problemes
SEP_INGREDIENTS = ";"   # pour la liste INCI (',' pour produits_fictifs.csv)

# Nombre de produits proposés au pharmacien
NB_RECOMMANDATIONS = 3

# LLM : "aucun" (réponse générée par modèle de texte), "ollama" (local, gratuit)
LLM_FOURNISSEUR = "aucun"
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODELE = "mistral"
