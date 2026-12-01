"""
Objets de marché : chaque objet est lié à un compte budgétaire (ex. 6115).
Le compte d'un marché est celui de son objet ; il s'imprime dans les rapports PDF et Word.
La liste est extensible : on peut saisir un nouvel objet (avec son compte) depuis le formulaire marché.
"""
from flask import Blueprint, jsonify

from extensions import db
from models import ObjetMarche

objets_bp = Blueprint("objets", __name__)


def compte_marche(marche):
    """Compte du marché (celui de son objet), ou None pour un ancien marché sans objet choisi."""
    if getattr(marche, "id_objet", None):
        o = db.session.get(ObjetMarche, marche.id_objet)
        return o.compte if o else None
    return None


def infos_objet(marche):
    """À insérer dans le JSON d'un marché : {"id_objet": ..., "compte": ...}."""
    return {"id_objet": getattr(marche, "id_objet", None), "compte": compte_marche(marche)}


def resoudre_objet(data):
    """
    Renseigne data["id_objet"] à partir des données du formulaire :
    - id_objet fourni            -> objet existant, rien à faire ;
    - sinon objet (texte) + compte -> réutilise l'objet de même libellé ou le crée avec son compte.
    Retourne un message d'erreur, ou None si tout va bien. Ne fait pas de commit.
    """
    if data.get("id_objet"):
        return None
    libelle = (data.get("objet") or "").strip()
    if not libelle:
        return None
    existant = ObjetMarche.query.filter(db.func.lower(ObjetMarche.libelle) == libelle.lower()).first()
    if existant:
        data["id_objet"] = existant.id
        data["objet"] = existant.libelle
        return None
    compte = (data.get("compte") or "").strip()
    if not compte:
        return "Le compte est obligatoire pour un nouvel objet."
    if len(compte) > 10:
        return "Le compte ne doit pas dépasser 10 caractères."
    nouveau = ObjetMarche(compte=compte, libelle=libelle)
    db.session.add(nouveau)
    db.session.flush()  # obtient l'id sans valider la transaction
    data["id_objet"] = nouveau.id
    return None


@objets_bp.route("/objets", methods=["GET"])
def lister_objets():
    return jsonify([{"id": o.id, "compte": o.compte, "libelle": o.libelle}
                    for o in ObjetMarche.query.order_by(ObjetMarche.compte, ObjetMarche.libelle).all()])
