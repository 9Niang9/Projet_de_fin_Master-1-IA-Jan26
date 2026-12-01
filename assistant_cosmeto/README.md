# Assistant conseil cosmétique pour pharmaciens (Projet M1 IA)

Prototype académique : aide au conseil cosmétique à partir des données Open Beauty Facts
(licence ODbL, attribution obligatoire). Ce n'est ni un diagnostic ni un avis médical.

## Installation et lancement
```
pip install streamlit pandas scikit-learn requests
cd assistant_cosmeto
python preparer_catalogue.py "../data_Open Beauty Facts/products_clean.csv"   # crée data/catalogue_obf.csv
streamlit run app.py
python evaluation/evaluer.py                                              # évaluation
```

## Organisation
| Fichier | Rôle | Responsable |
|---|---|---|
| `prepare_obf.py` (déjà dans le dépôt) | Nettoyage brut Open Beauty Facts → `products_clean.csv` | Mamadou |
| `preparer_catalogue.py` | Filtre France, exclut les produits hors périmètre, déduit catégorie / type de peau / problèmes → `data/catalogue_obf.csv` | commun |
| `recherche.py` | Recherche TF-IDF (remplaçable par embeddings + Chroma, même méthode `scores()`) | Mamadou |
| `regles_securite.py` | Règles v1 (Règlement 1223/2009 + conseil officinal), signaux d'alerte | Ibrahima |
| `moteur.py` | Contre-indications + score + choix des produits | Ibrahima |
| `llm.py` | Prompts et rédaction de la réponse (le LLM ne choisit pas les produits) | Ibrahima |
| `app.py` | Interface Streamlit | Ibrahima |
| `evaluation/evaluer.py` | 17 cas tests : sécurité, couverture, pertinence, alertes | commun |
| `data/produits_fictifs.csv` | Mini-catalogue de test (18 produits) pour démontrer les règles | – |

## Pipeline
Question + profil → signaux d'alerte (orientation médecin) → règles de sécurité sur la liste INCI
(exclusion / précaution) → score (problèmes traités, type de peau, similarité TF-IDF, pénalité par précaution)
→ top 3 produits → réponse rédigée (modèle de texte ou LLM local Ollama) avec motifs et lien vers la fiche OBF.

## Limites connues (à mettre dans le rapport)
- OBF ne contient ni type de peau ni indication : ils sont déduits par mots-clés et par actifs (approximation).
- Le marqueur `aha_bha_peel` de `prepare_obf.py` se déclenche surtout sur l'acide citrique (correcteur de pH) :
  beaucoup de faux positifs. Le moteur n'utilise donc pas ce marqueur et applique ses propres règles sur la liste INCI.
- Les concentrations ne sont pas connues : les règles ne peuvent pas vérifier les seuils de l'Annexe III.
- Données majoritairement françaises / européennes, peu représentatives du marché sénégalais.

## Activer un LLM (optionnel)
Installer Ollama, `ollama pull mistral`, puis `LLM_FOURNISSEUR = "ollama"` dans `config.py`.
