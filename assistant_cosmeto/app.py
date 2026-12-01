# -*- coding: utf-8 -*-
"""
Interface Streamlit de l'assistant.
Lancement :  streamlit run app.py
"""
import streamlit as st

from moteur import charger_catalogue, recommander, resumer_besoin
from llm import generer_reponse, construire_prompt
from regles_securite import AVERTISSEMENT

st.set_page_config(page_title="Assistant conseil cosmétique", page_icon="💊", layout="wide")
st.title("💊 Assistant conseil cosmétique – officine")
st.caption(AVERTISSEMENT + " Données : Open Beauty Facts (licence ODbL).")


@st.cache_data
def catalogue():
    return charger_catalogue()


df = catalogue()

# Listes proposées dans les menus (tirées du catalogue)
types_peau = sorted({t for liste in df["types_peau_liste"] for t in liste} - {"tous", "bebe"})
problemes = sorted({p for liste in df["problemes_liste"] for p in liste})
categories = [""] + sorted(df["categorie"].dropna().unique())

# ---------------- Profil du client (barre latérale) ----------------
with st.sidebar:
    st.header("Profil du client")
    type_peau = st.selectbox("Type de peau", types_peau)
    probs = st.multiselect("Problèmes de peau", problemes)
    categorie = st.selectbox("Type de produit recherché (optionnel)", categories)
    age = st.number_input("Âge", min_value=0, max_value=110, value=30)
    grossesse = st.checkbox("Grossesse ou allaitement")
    sensible = st.checkbox("Peau sensible / réactive")
    isotretinoine = st.checkbox("Traitement isotrétinoïne en cours")
    soleil = st.checkbox("Exposition solaire importante")
    allergies_txt = st.text_input("Allergies connues (séparées par des virgules)",
                                  placeholder="ex : parfum, lanolin")

question = st.text_area("Question du pharmacien",
                        placeholder="Ex : cliente de 25 ans, boutons sur le menton, "
                                    "que lui conseiller ?")

if st.button("Obtenir un conseil", type="primary"):
    profil = {
        "type_peau": type_peau, "problemes": probs, "categorie": categorie,
        "age": age, "grossesse": grossesse, "peau_sensible": sensible,
        "traitement_isotretinoine": isotretinoine, "exposition_solaire": soleil,
        "allergies": [a.strip() for a in allergies_txt.split(",") if a.strip()],
    }
    res = recommander(profil, question, df)

    # Résumé du besoin : le pharmacien vérifie et corrige le profil si besoin (F-01)
    st.info("**Besoin compris :** " + resumer_besoin(profil, question)
            + "  \nSi c'est inexact, corrigez le profil à gauche puis relancez.")

    # Demande trop floue : question de clarification (T-07)
    if res.get("clarification"):
        st.warning(res["clarification"])
        st.stop()

    # Alerte médicale : on bloque
    if res.get("alerte_medicale"):
        st.error(res["message"])
        st.write("Signaux repérés :", ", ".join(res["alerte_medicale"]))
        st.stop()

    col1, col2 = st.columns([3, 2])
    with col1:
        st.subheader("Réponse de l'assistant")
        st.markdown(generer_reponse(profil, question, res))
    with col2:
        st.subheader("Produits retenus")
        for p in res["recommandations"]:
            with st.container(border=True):
                st.markdown(f"**{p['nom']}** – {p['marque']}  \n{p['categorie']} · score {p['score']}")
                if p["source"]:
                    st.markdown(f"[Fiche Open Beauty Facts]({p['source']})")
                # Date de la fiche : l'emballage actuel peut avoir changé depuis
                if p["date_maj"]:
                    st.caption(f"Fiche mise à jour le {p['date_maj']} – vérifier l'emballage actuel")
                else:
                    st.caption("Date de mise à jour inconnue – vérifier l'emballage actuel")
                st.caption(p["ingredients"])
                for a in p["avertissements"]:
                    st.warning(a)
        if res["exclus"]:
            with st.expander(f"Produits exclus ({len(res['exclus'])})"):
                for p in res["exclus"]:
                    st.markdown(f"- **{p['nom']}** : {' / '.join(p['motifs'])}")

    with st.expander("Voir le prompt envoyé au LLM (transparence)"):
        st.code(construire_prompt(profil, question, res))
