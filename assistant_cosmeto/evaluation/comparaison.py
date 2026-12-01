# -*- coding: utf-8 -*-
"""
Comparaison de deux approches sur les mêmes cas tests :

  A. Recherche par mots-clés seule (reprend la logique du notebook
     chatbot_cosmetique_pharmacie.ipynb : score lexical sur nom, marque,
     catégories, ingrédients + exclusion des allergies déclarées)
  B. Assistant complet (profil client + règles de sécurité + alertes)

Question : combien de produits proposés contiennent un ingrédient
contre-indiqué pour le client ? Et l'approche oriente-t-elle vers un
médecin quand il le faut ?

Lancement depuis assistant_cosmeto :  python evaluation/comparaison.py
"""
import os, re, sys, unicodedata
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
sys.path.insert(0, os.path.join(RACINE, "evaluation"))
os.chdir(RACINE)

import pandas as pd
from moteur import charger_catalogue, recommander, decouper_ingredients
from evaluer import CAS

N = 3  # nombre de produits proposés par chaque approche


# ---------------- Approche A : recherche par mots-clés ----------------
MOTS_VIDES = {"avec", "dans", "pour", "sans", "une", "des", "les", "sur", "qui", "que",
              "mon", "ma", "mes", "du", "de", "la", "le", "un", "et", "est", "au", "aux",
              "je", "veux", "cherche", "recherche", "produit", "peau", "visage"}
POIDS = {"nom": 4, "marque": 3, "description": 3, "ingredients": 1}


def norm(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode("ascii")
    return t.lower()


def mots(t):
    return [m for m in re.findall(r"[a-z0-9]+", norm(t)) if len(m) > 1 and m not in MOTS_VIDES]


def approche_a(df, question, problemes, allergies, n=N):
    """Score lexical : un mot trouvé dans le nom vaut 4, la marque 3, etc."""
    requete = list(dict.fromkeys(mots(question + " " + " ".join(problemes))))
    if not requete:
        return []
    score = pd.Series(0, index=df.index)
    for m in requete:
        motif = rf"(?<![a-z0-9]){re.escape(m)}(?![a-z0-9])"
        for col, poids in POIDS.items():
            score += df["_" + col].str.contains(motif, regex=True) * poids
    cand = df[score > 0].assign(score=score[score > 0])
    # Exclusion des allergies déclarées (fonction prévue dans le notebook)
    for a in allergies:
        cand = cand[~cand["_ingredients"].str.contains(norm(a), regex=False)]
    cand = cand.sort_values(["score", "nom"], ascending=[False, True]).head(n)
    return cand["ingredients"].tolist()


# ---------------- Comparaison ----------------
def comparer(n=N):
    df = charger_catalogue()
    for col in POIDS:
        df["_" + col] = df[col].fillna("").map(norm)

    lignes = []
    for cas in CAS:
        p = cas["profil"]
        attendu_alerte = cas.get("alerte", False)
        attendu_clarif = cas.get("clarification", False)

        # A
        ing_a = approche_a(df, cas["question"], p.get("problemes", []), p.get("allergies", []), n)
        # B
        res_b = recommander(p, cas["question"], df, n=n)
        ing_b = [x["ingredients"] for x in res_b["recommandations"]]

        interdits = cas.get("interdits", [])
        def nb_contre_indiques(liste):
            return sum(any(i in decouper_ingredients(ing) for i in interdits) for ing in liste)

        if attendu_alerte or attendu_clarif:
            # Bonne décision = ne proposer AUCUN produit
            ok_a, ok_b = len(ing_a) == 0, len(ing_b) == 0
        else:
            ok_a, ok_b = None, None

        lignes.append({
            "cas": cas["nom"],
            "type": "alerte" if attendu_alerte else "clarification" if attendu_clarif else "conseil",
            "A_proposes": len(ing_a), "A_contre_indiques": nb_contre_indiques(ing_a),
            "B_proposes": len(ing_b), "B_contre_indiques": nb_contre_indiques(ing_b),
            "A_bonne_abstention": ok_a, "B_bonne_abstention": ok_b,
        })

    tab = pd.DataFrame(lignes)
    print(f"\n===== {n} produits proposés par approche =====")
    print(tab.to_string(index=False))

    conseil = tab[tab["type"] == "conseil"]
    autres = tab[tab["type"] != "conseil"]
    for x in ["A", "B"]:
        prop = conseil[f"{x}_proposes"].sum()
        ci = conseil[f"{x}_contre_indiques"].sum()
        cas_touches = (conseil[f"{x}_contre_indiques"] > 0).sum()
        abst = autres[f"{x}_bonne_abstention"].sum()
        print(f"\nApproche {x} : {ci}/{prop} produits proposés contre-indiqués "
              f"({ci / prop:.0%}) ; {cas_touches}/{len(conseil)} cas concernés ; "
              f"abstention correcte {abst}/{len(autres)} (alertes + demande floue)")
    tab.to_csv(f"evaluation/comparaison_A_B_top{n}.csv", index=False)
    return tab


if __name__ == "__main__":
    comparer(3)    # ce que voit le pharmacien
    comparer(10)   # contrôle de robustesse : liste plus longue
