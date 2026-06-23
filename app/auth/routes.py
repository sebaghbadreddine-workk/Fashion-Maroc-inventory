from flask import render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required
from . import auth_bp
from ..models import Utilisateur
from .. import db

@auth_bp.route('/')
def index():
    return "Auth blueprint is working"

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # Le formulaire transmet l'identifiant sous le nom 'email'
        username = request.form.get('email')
        password = request.form.get('password')
        
        user = Utilisateur.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash("Connexion réussie !", "success")
            return redirect(url_for('stock.dashboard'))
        else:
            flash("Identifiants incorrects (Username/Mot de passe erroné).", "danger")
            
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Vous êtes déconnecté avec succès.", "info")
    return redirect(url_for('auth.login'))
