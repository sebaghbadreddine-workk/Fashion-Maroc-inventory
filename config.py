import os
from dotenv import load_dotenv

# Charger les variables d'environnement depuis le fichier .env
load_dotenv()

class Config:
    """
    Configuration de base pour FASHION MAROC.
    SECRET_KEY configurable via la variable d'environnement SECRET_KEY.
    Connexion PostgreSQL par défaut pointant vers la base/schéma "cours_sql".
    """
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
