# -*- coding: utf-8 -*-
"""
Transforme products_clean.csv (Open Beauty Facts, préparé par prepare_obf.py)
en catalogue utilisable par le moteur : data/catalogue_obf.csv

Open Beauty Facts ne donne ni le type de peau ni le problème traité.
On les DÉDUIT par mots-clés (français + anglais) dans le nom du produit
et ses catégories. C'est une approximation : à signaler dans le rapport.

Lancement :
  python preparer_catalogue.py "chemin/vers/products_clean.csv"
"""
import sys
import unicodedata
import pandas as pd

PAYS = "en:france"   # mettre None pour garder tous les pays


def norm(t):
    t = str(t).lower()
    t = unicodedata.normalize("NFD", t)
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


# Produits hors périmètre du conseil cosmétique peau
EXCLURE = ["toothpaste", "dentifrice", "mouthwash", "bain de bouche", "dental", "dentaire",
           "hair-dye", "coloration", "colorant", "hair color", "teinture", "food", "perfume", "parfums", "eau-de-toilette",
           "eau de parfum", "nail", "vernis", "accessories", "makeup", "maquillage",
           "mascara", "rouge a levres", "fond de teint", "animal", "complement",
           "vaisselle", "lessive", "menage", "dishwash", "laundry",
           "cire", "epilat", "wax", "rasage", "shaving", "after shave"]

# Catégorie (la première trouvée est retenue, l'ordre compte)
CATEGORIES = {
    "solaire": ["sun", "solaire", "spf", "ecran"],
    "deodorant": ["deodorant", "anti-perspirant", "antitranspirant"],
    "shampooing": ["shampoo", "shampooing", "apres-shampooing", "conditioner", "hair"],
    "demaquillant": ["demaquill", "micellaire", "micellar", "make-up remover"],
    "nettoyant": ["cleanser", "nettoyant", "douche", "shower", "savon", "soap",
                  "gel lavant", "lavant", "wash", "bath", "bain"],
    "serum": ["serum"],
    "masque": ["mask", "masque"],
    "levres": ["lip", "levre"],
    "creme visage": ["face", "visage", "facial", "contour des yeux", "eye"],
    "creme corps": ["body", "corps", "hand", "mains", "pieds", "lait", "milk", "baume", "balm"],
    "hydratant": ["creme", "cream", "lotion", "hydrat", "moistur"],
}

# Problèmes traités
PROBLEMES = {
    "acne": ["acne", "imperfection", "blemish", "bouton", "purifi", "points noirs",
             "blackhead", "sebo", "matifi"],
    "secheresse": ["peau seche", "peaux seches", "dry skin", "nourri", "nutri", "relipid",
                   "tres seche", "xero", "dry"],
    "deshydratation": ["hydrat", "moistur"],
    "rides": ["anti-age", "anti-rides", "rides", "wrinkle", "anti-aging", "ageing",
              "raffermi", "firming", "lifting"],
    "taches": ["tache", "dark spot", "pigment", "anti-taches", "eclaircis"],
    "teint terne": ["eclat", "radiance", "glow", "lumin"],
    "rougeurs": ["rougeur", "redness", "anti-rougeurs", "couperose", "rosacee"],
    "irritation": ["apais", "sooth", "calm", "reparat", "cicatri"],
    "eczema": ["atopi", "eczema", "demangeaison", "itch"],
    "pellicules": ["pellicul", "dandruff", "antipellicul"],
    "protection solaire": ["spf", "solaire", "sun", "ecran"],
    "transpiration": ["deodorant", "transpir", "perspirant"],
}

# Problèmes déduits des ACTIFS présents dans la liste INCI (complète les mots-clés)
ACTIFS = {
    "acne": ["salicylic acid", "zinc pca", "zinc gluconate", "azelaic acid", "benzoyl peroxide"],
    "rides": ["retinol", "retinal", "retinyl palmitate", "bakuchiol", "palmitoyl tripeptide-1"],
    "secheresse": ["ceramide np", "urea", "butyrospermum parkii butter", "squalane"],
    "deshydratation": ["sodium hyaluronate", "hyaluronic acid"],
    "rougeurs": ["azelaic acid", "centella asiatica extract", "madecassoside"],
    "irritation": ["allantoin", "panthenol", "bisabolol", "centella asiatica extract"],
    "taches": ["niacinamide", "tranexamic acid", "alpha-arbutin", "kojic acid"],
    "teint terne": ["ascorbic acid", "ascorbyl glucoside", "3-o-ethyl ascorbic acid"],
}

# Types de peau
TYPES = {
    "grasse": ["peau grasse", "peaux grasses", "oily", "grasse"],
    "mixte": ["mixte", "combination"],
    "seche": ["seche", "dry"],
    "sensible": ["sensible", "sensitive", "reactive", "intoleran"],
    "normale": ["peau normale", "peaux normales", "normal skin"],
    "bebe": ["bebe", "baby", "nourrisson", "enfant", "kids"],
}


def trouver(texte, dico, premier=False):
    res = [k for k, mots in dico.items() if any(m in texte for m in mots)]
    return (res[:1] if premier else res)


def nettoyer_tag(tags):
    """'en:facial-creams,fr:cremes' -> 'facial creams, cremes'"""
    if pd.isna(tags):
        return ""
    return ", ".join(t.split(":")[-1].replace("-", " ") for t in str(tags).split(","))


def main(chemin):
    df = pd.read_csv(chemin, low_memory=False)
    if PAYS:
        df = df[df["countries_tags"].fillna("").str.contains(PAYS)]

    lignes = []
    for _, r in df.iterrows():
        cat_txt = nettoyer_tag(r["categories_tags"])
        texte = norm(f"{r['product_name']} {cat_txt}")
        if any(m in texte for m in EXCLURE):
            continue
        cat = trouver(texte, CATEGORIES, premier=True)
        probs = trouver(texte, PROBLEMES)
        # Shampooings / déodorants : on ne garde que leurs problèmes propres
        # (ex : "shampooing purifiant" = cheveux gras, pas acné)
        if cat and cat[0] == "shampooing":
            probs = [p for p in probs if p == "pellicules"]
        if cat and cat[0] == "deodorant":
            probs = [p for p in probs if p == "transpiration"]
        ingr = [i.strip() for i in str(r["ingredients_list_str"]).split(";")]
        for pb, actifs in ACTIFS.items():
            if cat and cat[0] in ("shampooing", "deodorant"):
                break  # les actifs peau ne s'appliquent pas aux cheveux / aisselles
            if pb not in probs and any(a in ingr for a in actifs):
                probs.append(pb)
        types = trouver(texte, TYPES)
        if not cat:          # produit non identifiable -> ignoré
            continue
        if not types:
            types = ["tous"]  # pas de mention -> tous types de peau
        lignes.append({
            "id": str(r["code"]),
            "nom": str(r["product_name"]).strip(),
            "marque": str(r["brands"]).replace("-", " ") if pd.notna(r["brands"]) else "",
            "categorie": cat[0],
            "types_peau": ";".join(types),
            "problemes": ";".join(probs),
            "ingredients": r["ingredients_list_str"],
            "description": f"{r['product_name']} ({cat_txt})" if cat_txt else str(r["product_name"]),
            "allergenes": r["allergens_str"] if pd.notna(r["allergens_str"]) else "",
            "source": r["url"],
            # Date de dernière modification de la fiche OBF (ex : 2025-05-26)
            "date_maj": str(r["last_modified_t"])[:10] if pd.notna(r["last_modified_t"]) else "",
        })

    out = pd.DataFrame(lignes).drop_duplicates(subset=["nom", "marque"])
    out.to_csv("data/catalogue_obf.csv", index=False)
    print(f"Produits lus : {len(df)} | catalogue final : {len(out)}")
    print(out["categorie"].value_counts().to_string())
    print("\nProblèmes déduits :")
    print(out["problemes"].str.split(";").explode().value_counts().to_string())


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../data_Open Beauty Facts/products_clean.csv")
