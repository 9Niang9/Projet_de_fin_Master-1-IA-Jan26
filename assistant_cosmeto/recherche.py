# -*- coding: utf-8 -*-
"""
Recherche dans le catalogue à partir de la question du pharmacien.

Version simple : TF-IDF + similarité cosinus (scikit-learn, aucun téléchargement).
-> Mamadou peut remplacer cette classe par la version embeddings + Chroma
   en gardant la même méthode scores(question) qui renvoie un score par produit.
"""
import unicodedata
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def _norm(t):
    t = str(t).lower()
    t = unicodedata.normalize("NFD", t)
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


class Recherche:
    def __init__(self, df):
        # Texte indexé : nom + description + problèmes + types de peau
        self.textes = (df["nom"].fillna("") + " " + df["description"].fillna("") + " "
                       + df["problemes"].fillna("").str.replace(";", " ") + " "
                       + df["types_peau"].fillna("").str.replace(";", " ")).apply(_norm).tolist()
        self.vect = TfidfVectorizer(ngram_range=(1, 2))
        self.matrice = self.vect.fit_transform(self.textes)

    def scores(self, question):
        """Un score entre 0 et 1 par produit (même ordre que le DataFrame)."""
        q = self.vect.transform([_norm(question)])
        return cosine_similarity(q, self.matrice)[0].tolist()
