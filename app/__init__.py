from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()

# Configuration globale de Flask-Login
login_manager.login_view = "auth.login"
login_manager.login_message = "Veuillez vous connecter pour accéder à cette page."
login_manager.login_message_category = "info"


@login_manager.user_loader
def load_user(user_id):
    # Récupération de l'utilisateur actif à partir de la session
    from app.models import Utilisateur

    return Utilisateur.query.get(int(user_id))


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    from .auth import auth_bp
    from .stock import stock_bp
    from .api import api_bp

    # Enregistrement des blueprints applicatifs
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(stock_bp, url_prefix="/stock")
    app.register_blueprint(api_bp, url_prefix="/api/v1")

    from flask import redirect, url_for
    @app.route('/')
    def index():
        return redirect(url_for('auth.login'))

    # Création des tables si elles n'existent pas
    with app.app_context():
        db.create_all()

    return app