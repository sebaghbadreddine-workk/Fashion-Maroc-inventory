from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from . import stock_bp
from ..models import Stock, Produit, Commande, LigneCommande, Categorie
from .. import db
from sqlalchemy.orm import joinedload

@stock_bp.route('/')
def index():
    return "Stock blueprint is working"

@stock_bp.route('/dashboard')
@login_required
def dashboard():
    # Chargement anticipé des relations pour éviter le problème N+1
    stocks = Stock.query.options(joinedload(Stock.produit)).all()

    try:
        total_products = Produit.query.count()
    except Exception:
        total_products = len(stocks)

    total_stock_entries = len(stocks)
    count_sain = sum(1 for s in stocks if s.etat_alerte == 'SAIN')
    count_alerte = sum(1 for s in stocks if s.etat_alerte == 'ALERTE')
    count_rupture = sum(1 for s in stocks if s.etat_alerte == 'RUPTURE')

    health_pct = int((count_sain / total_stock_entries) * 100) if total_stock_entries else 100

    # Tri des articles en alerte par gravité (ruptures en priorité)
    severity = {'RUPTURE': 0, 'ALERTE': 1}
    alert_rows = [s for s in stocks if s.etat_alerte in ('ALERTE', 'RUPTURE')]
    alert_rows.sort(key=lambda s: (severity.get(s.etat_alerte, 2), s.quantite_disponible if s.quantite_disponible is not None else 0))

    alert_items = []
    for s in alert_rows:
        p = s.produit
        alert_items.append({
            'id_produit': getattr(p, 'id', None),
            'designation': getattr(p, 'designation', '—'),
            'quantite_disponible': s.quantite_disponible,
            'seuil_alerte': s.seuil_alerte,
            'etat_alerte': s.etat_alerte,
        })

    try:
        pending_orders = Commande.query.filter(Commande.statut.in_(['EN_COURS', 'EN_ATTENTE', 'PARTIEL'])).order_by(Commande.date_commande.desc()).all()
    except Exception:
        pending_orders = []

    role = (getattr(current_user, 'role', '') or '').upper()
    if role == 'GERANT':
        role_label = 'Gérant'
    elif role == 'RESPONSABLE_STOCK':
        role_label = 'Responsable Stock'
    else:
        role_label = getattr(current_user, 'username', 'Utilisateur')

    welcome = f"Bienvenue, {role_label} {getattr(current_user, 'username', '')}".strip()

    return render_template('stock/dashboard.html',
                           total_products=total_products,
                           total_stock_entries=total_stock_entries,
                           count_sain=count_sain,
                           count_alerte=count_alerte,
                           count_rupture=count_rupture,
                           health_pct=health_pct,
                           alert_items=alert_items,
                           pending_orders=pending_orders,
                           welcome=welcome)


@stock_bp.route('/reception/<int:commande_id>', methods=['GET', 'POST'])
@login_required
def reception(commande_id):
    commande = Commande.query.get_or_404(commande_id)
    lignes = LigneCommande.query.filter_by(id_commande=commande_id).all()

    if request.method == 'POST':
        try:
            # Traitement transactionnel de la réception
            for ligne in lignes:
                # Récupération de la quantité reçue pour cette ligne de produit
                input_name = f'quantite_recue_{ligne.id_produit}'
                raw_val = request.form.get(input_name)
                
                if raw_val is None or raw_val.strip() == '':
                    raise ValueError(f"La quantité saisie pour '{ligne.produit.designation}' ne peut pas être vide.")
                
                try:
                    quantite_recue = int(raw_val)
                except ValueError:
                    raise ValueError(f"La quantité saisie pour '{ligne.produit.designation}' n'est pas un nombre entier valide.")
                
                if quantite_recue < 0:
                    raise ValueError(f"La quantité reçue pour '{ligne.produit.designation}' ne peut pas être négative.")
                
                # Récupération ou création de l'enregistrement de stock
                stock = Stock.query.filter_by(id_produit=ligne.id_produit).first()
                if not stock:
                    stock = Stock(id_produit=ligne.id_produit, quantite_disponible=0, seuil_alerte=5)
                    db.session.add(stock)
                
                stock.quantite_disponible += quantite_recue
                ligne.quantite_effectuee += quantite_recue

            # Détermination du statut de la commande selon les livraisons partielles/totales
            all_delivered = True
            any_delivered = False
            
            for ligne in lignes:
                if ligne.quantite_effectuee < ligne.quantite_commandee:
                    all_delivered = False
                if ligne.quantite_effectuee > 0:
                    any_delivered = True
            
            if all_delivered:
                commande.statut = 'LIVREE'
            elif any_delivered:
                commande.statut = 'PARTIEL'
            
            # Validation de la transaction globale
            db.session.commit()
            
            flash(f"Réception de la commande #{commande_id} enregistrée avec succès !", "success")
            return redirect(url_for('stock.dashboard'))

        except Exception as e:
            # Annulation de la transaction en cas d'erreur de traitement
            db.session.rollback()
            flash(f"Échec de la réception : {str(e)}", "danger")
            lignes = LigneCommande.query.filter_by(id_commande=commande_id).all()

    return render_template('stock/reception.html', commande=commande, lignes=lignes)


@stock_bp.route('/rapports')
@login_required
def rapports():
    try:
        # Agrégation de la valeur financière du stock par catégorie d'articles
        results = db.session.query(
            Categorie.nom,
            db.func.sum(Stock.quantite_disponible * Produit.prix)
        ).join(
            Produit, Categorie.id == Produit.id_categorie
        ).join(
            Stock, Produit.id == Stock.id_produit
        ).group_by(
            Categorie.nom
        ).all()
    except Exception as e:
        results = []
        print("Error fetching reports:", e)

    labels = []
    values = []
    total_valeur = 0.0

    for cat_name, val in results:
        val_float = float(val) if val is not None else 0.0
        labels.append(cat_name)
        values.append(round(val_float, 2))
        total_valeur += val_float

    return render_template('stock/rapports.html', 
                           labels=labels, 
                           values=values, 
                           total_valeur=total_valeur)
