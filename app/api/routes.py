from flask import jsonify, request
from . import api_bp
from ..models import Produit, Stock, Commande, LigneCommande, Categorie
from .. import db

@api_bp.route('/articles', methods=['GET'])
def get_articles():
    """GET /api/v1/articles
    Returns the complete list of products from PostgreSQL with stock levels and categories.
    """
    try:
        articles = Produit.query.all()
        data = []
        for art in articles:
            stock_qty = art.stock.quantite_disponible if art.stock else 0
            seuil = art.stock.seuil_alerte if art.stock else 0
            data.append({
                "id": art.id,
                "nom": art.designation,
                "prix": float(art.prix) if art.prix is not None else 0.0,
                "taille": art.tail or "",
                "couleur": art.couleur or "",
                "quantite_dispo": stock_qty,
                "seuil_min": seuil,
                "emplacement": art.stock.emplacement if (art.stock and art.stock.emplacement) else "",
                "categorie": art.categorie.nom if art.categorie else ""
            })
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@api_bp.route('/alertes', methods=['GET'])
def get_alertes():
    """GET /api/v1/alertes
    Returns only the products that are in rupture or warning/alert stock level.
    """
    try:
        stocks_in_alert = Stock.query.all()
        data = []
        for s in stocks_in_alert:
            if s.quantite_disponible <= s.seuil_alerte:
                art = s.produit
                if not art:
                    continue
                data.append({
                    "id": art.id,
                    "nom": art.designation,
                    "prix": float(art.prix) if art.prix is not None else 0.0,
                    "taille": art.tail or "",
                    "couleur": art.couleur or "",
                    "quantite_dispo": s.quantite_disponible,
                    "seuil_min": s.seuil_alerte,
                    "emplacement": s.emplacement or "",
                    "categorie": art.categorie.nom if art.categorie else "",
                    "etat_alerte": s.etat_alerte
                })
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@api_bp.route('/reception', methods=['POST'])
def post_reception():
    """POST /api/v1/reception
    Receives JSON payload after a mobile scan and executes atomic db transaction
    to update inventory levels and order statuses.
    """
    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"status": "error", "message": "Payload JSON invalide ou absent."}), 400

    article_id = payload.get("article_id")
    quantite_recue = payload.get("quantite_recue")
    commande_id = payload.get("commande_id")

    # Validation des paramètres requis
    if article_id is None or quantite_recue is None or commande_id is None:
        return jsonify({
            "status": "error", 
            "message": "Champs obligatoires manquants : 'article_id', 'quantite_recue' et 'commande_id' doivent etre fournis."
        }), 400

    try:
        quantite_recue = int(quantite_recue)
    except (ValueError, TypeError):
        return jsonify({"status": "error", "message": "La quantite recue doit etre un entier valide."}), 400

    if quantite_recue < 0:
        return jsonify({"status": "error", "message": "La quantite recue ne peut pas etre negative."}), 400

    # Vérification de l'existence de la commande et du produit dans la base de données
    commande = Commande.query.get(commande_id)
    if not commande:
        return jsonify({"status": "error", "message": f"La commande #{commande_id} n'existe pas."}), 404

    produit = Produit.query.get(article_id)
    if not produit:
        return jsonify({"status": "error", "message": f"L'article #{article_id} n'existe pas."}), 404

    # Vérification de l'association entre le produit et la commande cible
    ligne = LigneCommande.query.filter_by(id_commande=commande_id, id_produit=article_id).first()
    if not ligne:
        return jsonify({
            "status": "error", 
            "message": f"L'article #{article_id} n'est pas associe a la commande #{commande_id}."
        }), 400

    # Transaction atomique de mise à jour des stocks et du statut de la commande
    try:
        stock = Stock.query.filter_by(id_produit=article_id).first()
        if not stock:
            stock = Stock(id_produit=article_id, quantite_disponible=0, seuil_alerte=5)
            db.session.add(stock)

        stock.quantite_disponible += quantite_recue

        ligne.quantite_effectuee += quantite_recue

        # Recalcul du statut global de la commande en fonction de l'avancement de chaque ligne
        lignes_commande = LigneCommande.query.filter_by(id_commande=commande_id).all()
        all_delivered = True
        any_delivered = False

        for l in lignes_commande:
            if l.quantite_effectuee < l.quantite_commandee:
                all_delivered = False
            if l.quantite_effectuee > 0:
                any_delivered = True

        if all_delivered:
            commande.statut = 'LIVREE'
        elif any_delivered:
            commande.statut = 'PARTIEL'

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Stock mis a jour avec succes"
        }), 201

    except Exception as e:
        # Annulation de la transaction en cas d'erreur de base de données
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": f"Erreur de transaction : {str(e)}"
        }), 400
