# -*- coding: utf-8 -*-
"""
Moteur de recommandation + contre-indications.

Étapes :
  1. Vérifier les signaux d'alerte (orientation médecin)
  2. Charger le catalogue
  3. Appliquer les règles de sécurité à chaque produit
  4. Scorer les produits restants selon le profil (type de peau, problèmes, question)
  5. Renvoyer les meilleurs produits + les produits exclus avec leur motif
"""
import unicodedata
import pandas as pd

import config
from regles_securite import REGLES, SIGNAUX_ALERTE, MESSAGE_ORIENTATION, PLANTES_HUILES_ESSENTIELLES
from recherche import Recherche


def normaliser(texte):
    """Minuscules + suppression des accents (pour comparer facilement)."""
    texte = str(texte).lower().strip()
    texte = unicodedata.normalize("NFD", texte)
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def charger_catalogue(chemin=config.CHEMIN_PRODUITS):
    """Lit le CSV et renomme les colonnes selon config.COLONNES."""
    df = pd.read_csv(chemin)
    inverse = {v: k for k, v in config.COLONNES.items()}
    df = df.rename(columns=inverse)
    # Listes propres
    df["types_peau_liste"] = df["types_peau"].fillna("").apply(
        lambda x: [normaliser(t) for t in str(x).split(config.SEP_LISTE) if t.strip()])
    df["problemes_liste"] = df["problemes"].fillna("").apply(
        lambda x: [normaliser(p) for p in str(x).split(config.SEP_LISTE) if p.strip()])
    df["ingredients_liste"] = df["ingredients"].fillna("").apply(decouper_ingredients)
    for col in ["marque", "source", "categorie", "date_maj"]:
        if col not in df.columns:
            df[col] = ""
    df["marque"] = df["marque"].fillna("")
    df["source"] = df["source"].fillna("")
    df["date_maj"] = df["date_maj"].fillna("")
    return df


def decouper_ingredients(texte):
    """'aqua/water/eau; parfum/fragrance' -> ['aqua', 'water', 'eau', 'parfum', 'fragrance']"""
    res = []
    texte = str(texte).replace(". ", config.SEP_INGREDIENTS)   # certaines listes OBF utilisent le point
    for ing in texte.replace(",", config.SEP_INGREDIENTS).split(config.SEP_INGREDIENTS):
        for partie in ing.split("/"):
            partie = normaliser(partie).strip(" .")
            if partie:
                res.append(partie)
    return res


# Mots qui montrent qu'une demande est assez précise pour chercher dans le catalogue
MOTS_BESOIN = ["acne", "bouton", "imperfection", "point noir", "ride", "anti-age", "tache",
               "eclat", "terne", "sec", "hydrat", "rougeur", "rosacee", "irrit", "apais",
               "eczema", "atopi", "demange", "pellicul", "solaire", "soleil", "spf",
               "transpir", "deodorant", "nettoy", "demaquill", "creme", "serum", "masque",
               "shampo", "levre", "vergeture", "crevasse", "gras", "sensible", "bebe"]

QUESTION_CLARIFICATION = (
    "La demande est trop générale pour filtrer le catalogue. Pouvez-vous préciser "
    "le problème de peau (acné, sécheresse, rides, taches, rougeurs…) ou le type "
    "de produit recherché (crème, nettoyant, solaire…) ?"
)


def besoin_trop_flou(profil, question):
    """Vrai si ni le profil ni la question ne donnent un besoin exploitable (test T-07)."""
    if profil.get("problemes") or profil.get("categorie"):
        return False
    q = normaliser(question)
    return not any(mot in q for mot in MOTS_BESOIN)


def resumer_besoin(profil, question):
    """Résumé du besoin affiché au pharmacien pour qu'il le vérifie (exigence F-01)."""
    morceaux = [f"peau {profil.get('type_peau', 'non précisée')}"]
    if profil.get("problemes"):
        morceaux.append("problème(s) : " + ", ".join(profil["problemes"]))
    if profil.get("categorie"):
        morceaux.append("produit : " + profil["categorie"])
    if profil.get("age") is not None:
        morceaux.append(f"{profil['age']} ans")
    for cle, libelle in [("grossesse", "grossesse/allaitement"), ("peau_sensible", "peau sensible"),
                         ("traitement_isotretinoine", "sous isotrétinoïne"),
                         ("exposition_solaire", "exposition solaire")]:
        if profil.get(cle):
            morceaux.append(libelle)
    if profil.get("allergies"):
        morceaux.append("allergies : " + ", ".join(profil["allergies"]))
    resume = " · ".join(morceaux)
    if question.strip():
        resume += f' — demande : « {question.strip()} »'
    return resume


def detecter_alerte(texte):
    """Renvoie la liste des signaux d'alerte trouvés dans la question."""
    t = normaliser(texte)
    return [libelle for mot, libelle in SIGNAUX_ALERTE.items() if mot in t]


def conditions_actives(profil):
    """Transforme le profil client en liste de 'conditions' utilisées par les règles."""
    cond = ["tous"]
    if profil.get("grossesse"):
        cond.append("grossesse")
    if profil.get("age") is not None and profil["age"] < 3:
        cond.append("enfant_moins_3_ans")
    if profil.get("peau_sensible") or normaliser(profil.get("type_peau", "")) == "sensible":
        cond.append("peau_sensible")
    problemes = [normaliser(p) for p in profil.get("problemes", [])]
    if "eczema" in problemes:
        cond.append("eczema")
    if "rosacee" in problemes:
        cond.append("peau_sensible")
    if "acne" in problemes:
        cond.append("acne")
    if profil.get("traitement_isotretinoine"):
        cond.append("traitement_isotretinoine")
    if profil.get("exposition_solaire"):
        cond.append("exposition_solaire")
    return cond


def huiles_essentielles(ingredients):
    """Renvoie les ingrédients qui sont des huiles essentielles (nom de plante + 'oil')."""
    return [i for i in ingredients
            if "oil" in i and any(p in i for p in PLANTES_HUILES_ESSENTIELLES)]


def verifier_produit(ingredients, profil, conditions):
    """
    Applique les règles à un produit.
    Renvoie (exclu: bool, alertes: liste de dict).
    """
    alertes = []
    for regle in REGLES:
        if regle["condition"] not in conditions:
            continue
        if regle.get("huiles_essentielles"):
            trouves = huiles_essentielles(ingredients)
        else:
            trouves = [i for i in regle["ingredients"] if i in ingredients]
        if trouves:
            alertes.append({**regle, "ingredients_trouves": trouves})

    # Allergies déclarées par le client (comparaison simple sur le nom INCI)
    for allergie in profil.get("allergies", []):
        a = normaliser(allergie)
        if a and any(a in ing for ing in ingredients):
            alertes.append({
                "code": "AL", "niveau": "interdit",
                "motif": f"Contient '{allergie}', allergie déclarée par le client.",
                "source": "Déclaration du client", "ingredients_trouves": [a],
            })

    exclu = any(a["niveau"] in ("interdit", "deconseille") for a in alertes)
    return exclu, alertes


def recommander(profil, question="", catalogue=None, n=config.NB_RECOMMANDATIONS):
    """Fonction principale appelée par l'interface et par l'évaluation."""
    resultat = {"alerte_medicale": [], "recommandations": [], "exclus": []}

    # 1. Signaux d'alerte -> on s'arrête
    alertes = detecter_alerte(question)
    if alertes:
        resultat["alerte_medicale"] = alertes
        resultat["message"] = MESSAGE_ORIENTATION
        return resultat

    # 2. Demande trop floue -> on pose une question au lieu de deviner (T-07)
    if besoin_trop_flou(profil, question):
        resultat["clarification"] = QUESTION_CLARIFICATION
        return resultat

    # 3. Catalogue
    df = catalogue if catalogue is not None else charger_catalogue()
    conditions = conditions_actives(profil)

    # 3. Score de pertinence texte (recherche sur la question)
    scores_texte = Recherche(df).scores(question) if question.strip() else [0] * len(df)

    type_peau = normaliser(profil.get("type_peau", ""))
    problemes = [normaliser(p) for p in profil.get("problemes", [])]
    categorie = normaliser(profil.get("categorie", ""))

    candidats = []
    for idx, prod in df.reset_index(drop=True).iterrows():
        # Filtre catégorie (si demandée)
        if categorie and normaliser(prod["categorie"]) != categorie:
            continue
        communs = [p for p in problemes if p in prod["problemes_liste"]]
        exclu, alertes_prod = verifier_produit(prod["ingredients_liste"], profil, conditions)
        if exclu:
            resultat["exclus"].append({
                "id": prod["id"], "nom": prod["nom"], "pertinent": bool(communs),
                "motifs": [a["motif"] for a in alertes_prod
                           if a["niveau"] in ("interdit", "deconseille")],
                "codes": [a["code"] for a in alertes_prod],
            })
            continue

        # 4. Score : type de peau (2 pts) + problème traité (3 pts / problème) + texte
        score = 0
        types_prod = prod["types_peau_liste"]
        if type_peau and type_peau in types_prod:
            score += 2
        elif "tous" in types_prod:
            score += 1
        # Enfant de moins de 3 ans : uniquement les produits prévus pour bébé
        if "enfant_moins_3_ans" in conditions and "bebe" not in types_prod:
            continue
        score += 3 * len(communs)
        score += 2 * scores_texte[idx]
        # Pénalité de 1 point par précaution : à efficacité égale, on préfère le plus sûr
        nb_prudence = sum(1 for a in alertes_prod if a["niveau"] == "prudence")
        score -= nb_prudence

        # Si le client a des problèmes précis, le produit doit en traiter au moins un
        if problemes and not communs:
            continue
        if score <= 0:
            continue

        candidats.append({
            "id": prod["id"], "nom": prod["nom"], "marque": prod["marque"],
            "categorie": prod["categorie"], "source": prod["source"],
            "date_maj": prod["date_maj"],
            "description": prod["description"], "ingredients": prod["ingredients"],
            "score": round(float(score), 2),
            "problemes_traites": communs,
            "avertissements": [a["motif"] for a in alertes_prod if a["niveau"] == "prudence"],
            "codes": [a["code"] for a in alertes_prod],
        })

    candidats.sort(key=lambda c: c["score"], reverse=True)
    # Exclus : d'abord ceux qui auraient correspondu au besoin du client
    resultat["exclus"].sort(key=lambda e: e["pertinent"], reverse=True)
    resultat["recommandations"] = candidats[:n]
    resultat["conditions"] = conditions
    return resultat


# Petit test rapide : python moteur.py
if __name__ == "__main__":
    profil = {"type_peau": "mixte", "problemes": ["acne"], "grossesse": True, "allergies": []}
    r = recommander(profil, "boutons sur le menton, que conseiller ?")
    for p in r["recommandations"]:
        print("OK  ", p["id"], p["nom"], p["score"], p["avertissements"])
    for p in r["exclus"]:
        print("EXCL", p["id"], p["nom"], p["motifs"])
