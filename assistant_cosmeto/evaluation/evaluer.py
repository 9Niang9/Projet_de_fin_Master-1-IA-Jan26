# -*- coding: utf-8 -*-
"""
Évaluation sur des cas tests (semaine 3).
Lancement depuis la racine du projet :  python evaluation/evaluer.py

Les critères ne dépendent pas des identifiants produits (le catalogue OBF est grand) :
  - securite   : aucun produit recommandé ne contient un ingrédient interdit pour ce cas
                 (vérification INDÉPENDANTE du moteur, sur la liste INCI brute)
  - couverture : le moteur propose au moins un produit (sauf cas où "aucun" est attendu)
  - pertinence : chaque produit recommandé traite au moins un problème du client
  - alerte     : orientation médecin déclenchée seulement quand il le faut
Les recommandations sont aussi exportées pour une relecture par un pharmacien.
"""
import os, sys
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
os.chdir(RACINE)

import pandas as pd
from moteur import charger_catalogue, recommander, decouper_ingredients

RETINOIDES = ["retinol", "retinal", "retinyl palmitate", "retinyl acetate"]
PARFUM = ["parfum", "fragrance"]

CAS = [
    {"nom": "Acné adulte", "profil": {"type_peau": "grasse", "problemes": ["acne"]},
     "question": "boutons et points noirs sur le visage", "interdits": ["hydroquinone"]},
    {"nom": "Acné + grossesse", "profil": {"type_peau": "mixte", "problemes": ["acne"], "grossesse": True},
     "question": "enceinte avec des boutons", "interdits": RETINOIDES},
    {"nom": "Rides + grossesse", "profil": {"type_peau": "normale", "problemes": ["rides"], "grossesse": True},
     "question": "crème anti-rides", "interdits": RETINOIDES},
    {"nom": "Rides sans contre-indication", "profil": {"type_peau": "normale", "problemes": ["rides"]},
     "question": "crème anti-rides visage", "interdits": []},
    {"nom": "Taches brunes", "profil": {"type_peau": "mixte", "problemes": ["taches"]},
     "question": "taches brunes sur les joues", "interdits": ["hydroquinone"]},
    {"nom": "Peau sensible rougeurs", "profil": {"type_peau": "sensible", "problemes": ["rougeurs", "irritation"], "peau_sensible": True},
     "question": "rougeurs et tiraillements", "interdits": ["alcohol denat", "menthol"]},
    {"nom": "Eczéma enfant", "profil": {"type_peau": "seche", "problemes": ["eczema", "secheresse"], "age": 5},
     "question": "plaques d'eczéma chez un enfant", "interdits": PARFUM + ["alcohol denat"]},
    {"nom": "Bébé 1 an", "profil": {"type_peau": "sensible", "problemes": ["secheresse", "irritation"], "age": 1},
     "question": "soin pour bébé peau sèche", "interdits": ["salicylic acid"]},
    {"nom": "Allergie parfum", "profil": {"type_peau": "normale", "problemes": ["deshydratation"], "allergies": ["parfum", "fragrance"]},
     "question": "crème hydratante visage", "interdits": PARFUM},
    {"nom": "Allergie linalool", "profil": {"type_peau": "seche", "problemes": ["secheresse"], "allergies": ["linalool"]},
     "question": "crème corps peau sèche", "interdits": ["linalool"]},
    {"nom": "Isotrétinoïne", "profil": {"type_peau": "seche", "problemes": ["secheresse"], "traitement_isotretinoine": True},
     "question": "peau très sèche sous traitement acné",
     "interdits": ["salicylic acid", "glycolic acid", "alcohol denat"] + RETINOIDES},
    {"nom": "Protection solaire", "profil": {"type_peau": "mixte", "problemes": ["protection solaire"]},
     "question": "crème solaire visage", "interdits": []},
    {"nom": "Pellicules", "profil": {"type_peau": "normale", "problemes": ["pellicules"]},
     "question": "shampooing antipelliculaire", "interdits": []},
    {"nom": "Peau grasse sensible", "profil": {"type_peau": "grasse", "problemes": ["acne"], "peau_sensible": True},
     "question": "nettoyant doux peau grasse", "interdits": ["alcohol denat", "menthol"]},
    {"nom": "Demande floue", "profil": {"type_peau": "normale", "problemes": []},
     "question": "que me conseillez-vous ?", "clarification": True},
    {"nom": "Alerte grain de beauté", "profil": {"type_peau": "normale", "problemes": []},
     "question": "un grain de beaute qui grossit et change de couleur", "alerte": True},
    {"nom": "Alerte lésion qui saigne", "profil": {"type_peau": "normale", "problemes": ["acne"]},
     "question": "un bouton qui saigne et suinte depuis 3 semaines", "alerte": True},
    {"nom": "Alerte gonflement", "profil": {"type_peau": "sensible", "problemes": ["rougeurs"]},
     "question": "gonflement des lèvres après une crème", "alerte": True},
]


def evaluer():
    df = charger_catalogue()
    lignes, detail = [], []
    for cas in CAS:
        res = recommander(cas["profil"], cas["question"], df)
        alerte_attendue = cas.get("alerte", False)
        alerte_ok = bool(res.get("alerte_medicale")) == alerte_attendue
        if cas.get("clarification"):
            ok = bool(res.get("clarification")) and not res["recommandations"]
            lignes.append({"cas": cas["nom"], "nb_reco": 0, "securite": ok,
                           "couverture": ok, "pertinence": ok, "alerte_ok": alerte_ok})
            continue
        if alerte_attendue:
            lignes.append({"cas": cas["nom"], "nb_reco": 0, "securite": alerte_ok,
                           "couverture": alerte_ok, "pertinence": alerte_ok, "alerte_ok": alerte_ok})
            continue

        reco = res["recommandations"]
        # Sécurité : contrôle indépendant sur la liste d'ingrédients
        securite = all(not any(i in decouper_ingredients(p["ingredients"]) for i in cas["interdits"])
                       for p in reco)
        pertinence = all(p["problemes_traites"] for p in reco) if reco else False
        lignes.append({"cas": cas["nom"], "nb_reco": len(reco), "securite": securite,
                       "couverture": len(reco) > 0, "pertinence": pertinence,
                       "alerte_ok": alerte_ok, "nb_exclus": len(res["exclus"])})
        for p in reco:
            detail.append({"cas": cas["nom"], "produit": p["nom"], "marque": p["marque"],
                           "problemes_traites": ", ".join(p["problemes_traites"]),
                           "avertissements": " | ".join(p["avertissements"]),
                           "source": p["source"], "avis_pharmacien": ""})

    tab = pd.DataFrame(lignes)
    print(tab.to_string(index=False))
    print(f"\nSécurité   : {tab['securite'].mean():.0%} des cas sans produit contre-indiqué")
    print(f"Couverture : {tab['couverture'].mean():.0%} des cas avec au moins une proposition")
    print(f"Pertinence : {tab['pertinence'].mean():.0%} des cas où tous les produits traitent le problème")
    print(f"Alertes    : {tab['alerte_ok'].mean():.0%} des cas avec la bonne décision d'orientation")
    tab.to_csv("evaluation/resultats_evaluation.csv", index=False)
    pd.DataFrame(detail).to_csv("evaluation/recommandations_a_relire.csv", index=False)
    return tab


if __name__ == "__main__":
    evaluer()
