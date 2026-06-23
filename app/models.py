"""SQLAlchemy models mapping existing TP1 tables in stock vetement database.

We map standard model names to actual PostgreSQL table structures under the 'cours_sql' schema.
"""

from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

from . import db

# Rôles autorisés dans l'application (stockés en texte brut)
ROLES = ("GERANT", "RESPONSABLE_STOCK", "COMMERCIAL")


class Categorie(db.Model):
    __tablename__ = 'category'

    id = db.Column('id_category', db.Integer, primary_key=True)
    nom = db.Column('category_name', db.String(255), nullable=False)

    produits = db.relationship('Produit', back_populates='categorie', lazy='dynamic')

    def __repr__(self):
        return f"<Categorie id={self.id} nom={self.nom!r}>"


class Produit(db.Model):
    __tablename__ = 'article'

    id = db.Column('id_article', db.Integer, primary_key=True)
    designation = db.Column('libelle', db.String(255), nullable=False)
    prix = db.Column('prix_vente', db.Numeric(10, 2), nullable=False)
    id_categorie = db.Column('id_category', db.Integer, db.ForeignKey('category.id_category'), nullable=False)
    
    tail = db.Column(db.String(50))
    couleur = db.Column(db.String(50))

    categorie = db.relationship('Categorie', back_populates='produits')
    stock = db.relationship('Stock', back_populates='produit', uselist=False)
    lignes_commandes = db.relationship('LigneCommande', back_populates='produit', lazy='dynamic')

    def __repr__(self):
        return f"<Produit id={self.id} designation={self.designation!r}>"


class Stock(db.Model):
    __tablename__ = 'stock'

    # Clé primaire partagée (relation un-à-un avec Produit/Article)
    id_produit = db.Column('id_article', db.Integer, db.ForeignKey('article.id_article'), primary_key=True)
    quantite_disponible = db.Column('quantite_dispo', db.Integer, nullable=False, default=0)
    seuil_alerte = db.Column('seuil_min', db.Integer, nullable=False, default=0)
    emplacement = db.Column('empalcement', db.String(100))

    produit = db.relationship('Produit', back_populates='stock')

    @property
    def etat_alerte(self):
        """Return the inventory alert status used by templates:
        - 'RUPTURE' when quantite_disponible == 0
        - 'ALERTE' when quantite_disponible <= seuil_alerte
        - 'SAIN' otherwise
        """
        q = self.quantite_disponible or 0
        s = self.seuil_alerte or 0
        if q == 0:
            return 'RUPTURE'
        if q <= s:
            return 'ALERTE'
        return 'SAIN'

    def __repr__(self):
        return f"<Stock produit_id={self.id_produit} qty={self.quantite_disponible}>"


class Fournisseur(db.Model):
    __tablename__ = 'fournisseur'

    id = db.Column('id_four', db.Integer, primary_key=True)
    nom = db.Column(db.String(255), nullable=False)
    tel = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255))
    address = db.Column(db.String(255))

    commandes = db.relationship('Commande', back_populates='fournisseur', lazy='dynamic')

    @property
    def contact(self):
        return f"{self.tel} | {self.email}" if self.email else self.tel

    def __repr__(self):
        return f"<Fournisseur id={self.id} nom={self.nom!r}>"


class Commande(db.Model):
    __tablename__ = 'commande'

    id = db.Column('id_commande', db.Integer, primary_key=True)
    date_commande = db.Column(db.DateTime, default=datetime.utcnow)
    id_fournisseur = db.Column('id_four', db.Integer, db.ForeignKey('fournisseur.id_four'), nullable=False)
    statut = db.Column('statue', db.String(50), nullable=False)
    date_livraison_prev = db.Column('date_livre_pruev', db.DateTime)

    fournisseur = db.relationship('Fournisseur', back_populates='commandes')
    lignes = db.relationship('LigneCommande', back_populates='commande', lazy='dynamic')

    def __repr__(self):
        return f"<Commande id={self.id} statut={self.statut!r}>"


class LigneCommande(db.Model):
    __tablename__ = 'commande_detail'

    # Clé primaire composite (id_commande, id_produit)
    id_commande = db.Column(db.Integer, db.ForeignKey('commande.id_commande'), primary_key=True)
    id_produit = db.Column('id_article', db.Integer, db.ForeignKey('article.id_article'), primary_key=True)
    quantite_commandee = db.Column(db.Integer, nullable=False)
    quantite_effectuee = db.Column('quantite_effectue', db.Integer, nullable=False, default=0)
    prix_unitaire = db.Column(db.Numeric(10, 2))

    commande = db.relationship('Commande', back_populates='lignes')
    produit = db.relationship('Produit', back_populates='lignes_commandes')

    @property
    def ecart(self):
        """Difference between ordered and delivered quantities.
        Used in templates and business logic.
        """
        return (self.quantite_commandee or 0) - (self.quantite_effectuee or 0)

    @property
    def observation(self):
        return f"Prix unitaire: {self.prix_unitaire}" if self.prix_unitaire else ""

    def __repr__(self):
        return f"<LigneCommande commande={self.id_commande} produit={self.id_produit}>"


class Utilisateur(UserMixin, db.Model):
    __tablename__ = 'utilisateur'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<Utilisateur id={self.id} username={self.username!r} role={self.role!r}>"