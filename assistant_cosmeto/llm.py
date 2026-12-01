# -*- coding: utf-8 -*-
"""
Prompts du LLM et génération de la réponse.

Principe de sécurité : le LLM NE choisit PAS les produits.
Le moteur (moteur.py) filtre et choisit ; le LLM ne fait que rédiger
une réponse claire à partir de ces résultats (il ne peut pas en inventer).
"""
import requests
import config
from regles_securite import AVERTISSEMENT

PROMPT_SYSTEME = """Tu es un assistant d'aide au conseil cosmétique pour pharmaciens d'officine.
Règles strictes :
1. Tu recommandes UNIQUEMENT les produits fournis dans la liste ci-dessous. N'invente jamais de produit, de marque ou d'ingrédient.
2. Tu ne poses jamais de diagnostic médical et tu ne parles pas de médicaments.
3. Tu cites systématiquement les avertissements de sécurité fournis.
4. Si un produit a été exclu, tu expliques brièvement pourquoi.
5. Tu rappelles que la décision finale revient au pharmacien.
6. Réponse en français, courte, structurée : profil, produits conseillés (avec raison), précautions, conseil d'utilisation.
"""


def construire_prompt(profil, question, resultat):
    """Assemble le contexte (profil + résultats du moteur) envoyé au LLM."""
    lignes = [PROMPT_SYSTEME, "", "## Profil du client"]
    lignes.append(f"- Type de peau : {profil.get('type_peau', 'non précisé')}")
    lignes.append(f"- Problèmes : {', '.join(profil.get('problemes', [])) or 'aucun'}")
    lignes.append(f"- Grossesse/allaitement : {'oui' if profil.get('grossesse') else 'non'}")
    lignes.append(f"- Allergies : {', '.join(profil.get('allergies', [])) or 'aucune'}")
    lignes.append(f"\n## Question du pharmacien\n{question}")

    lignes.append("\n## Produits retenus par le moteur (seuls autorisés)")
    for p in resultat["recommandations"]:
        lignes.append(f"- [{p['id']}] {p['nom']} ({p['marque']}) : {p['description']}")
        for a in p["avertissements"]:
            lignes.append(f"    Précaution : {a}")

    lignes.append("\n## Produits exclus")
    for p in resultat["exclus"]:
        lignes.append(f"- [{p['id']}] {p['nom']} : {' / '.join(p['motifs'])}")

    lignes.append("\n## Ta réponse :")
    return "\n".join(lignes)


def reponse_modele(profil, question, resultat):
    """Réponse sans LLM (modèle de texte) : fonctionne toujours, utile pour la démo."""
    if resultat.get("alerte_medicale"):
        return (f"**{resultat['message']}**\n\nSignaux repérés : "
                + ", ".join(resultat["alerte_medicale"]))
    if resultat.get("clarification"):
        return resultat["clarification"]
    if not resultat["recommandations"]:
        return ("Aucun produit du catalogue ne correspond à ce profil en toute sécurité. "
                "Je conseille de demander l'avis du pharmacien titulaire ou d'un dermatologue.")

    txt = [f"Pour une peau **{profil.get('type_peau', 'non précisée')}**"
           + (f" avec **{', '.join(profil['problemes'])}**" if profil.get("problemes") else "")
           + ", voici ce que je propose :\n"]
    for i, p in enumerate(resultat["recommandations"], 1):
        raison = (f"traite : {', '.join(p['problemes_traites'])}"
                  if p["problemes_traites"] else "adapté au type de peau")
        lien = f" [fiche]({p['source']})" if p.get("source") else ""
        if p.get("date_maj"):
            lien += f" (mise à jour {p['date_maj']})"
        txt.append(f"{i}. **{p['nom']}** ({p['marque']}) — {raison}.{lien}")
        for a in p["avertissements"]:
            txt.append(f"   - Précaution : {a}")
    if resultat["exclus"]:
        txt.append(f"\n{len(resultat['exclus'])} produits écartés pour ce client, par exemple :")
        for p in resultat["exclus"][:5]:
            txt.append(f"- {p['nom']} : {p['motifs'][0]}")
    txt.append(f"\n_{AVERTISSEMENT}_")
    return "\n".join(txt)


def generer_reponse(profil, question, resultat):
    """Utilise le LLM choisi dans config.py, sinon la réponse modèle."""
    if (resultat.get("alerte_medicale") or resultat.get("clarification")
            or config.LLM_FOURNISSEUR == "aucun"):
        return reponse_modele(profil, question, resultat)

    if config.LLM_FOURNISSEUR == "ollama":
        try:
            r = requests.post(config.OLLAMA_URL, timeout=120, json={
                "model": config.OLLAMA_MODELE,
                "prompt": construire_prompt(profil, question, resultat),
                "stream": False,
            })
            return r.json()["response"] + f"\n\n_{AVERTISSEMENT}_"
        except Exception as e:
            return reponse_modele(profil, question, resultat) + f"\n\n(LLM indisponible : {e})"

    return reponse_modele(profil, question, resultat)
