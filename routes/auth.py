from flask import Blueprint, render_template, request, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required, current_user
from models.user import db, User
from utils import generate_confirmation_token, confirm_token, send_email

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        # Vérifier si l'utilisateur existe déjà
        user_exists = User.query.filter_by(email=email).first()
        if user_exists:
            flash('Cet email est déjà utilisé.', 'danger')
            return redirect(url_for('auth.register'))

        # Hasher le mot de passe
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        # Créer un nouvel utilisateur avec is_confirmed à False
        new_user = User(username=username, email=email, password=hashed_password, is_confirmed=False)
        db.session.add(new_user)
        db.session.commit()

        # Générer le token et envoyer l'e-mail de confirmation
        token = generate_confirmation_token(new_user.email)
        confirm_url = url_for('auth.confirm_email', token=token, _external=True)
        message = f"Bonjour {new_user.username},\n\nClique sur ce lien pour confirmer ton email : {confirm_url}"
        send_email("Confirmation de ton compte", new_user.email, message)

        flash("Inscription réussie. Un email de confirmation t’a été envoyé.", "info")
        return redirect(url_for('auth.login'))

    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            if not user.is_confirmed:
                flash("Tu dois confirmer ton adresse email avant de te connecter.", "warning")
                return redirect(url_for('auth.login'))

            login_user(user)
            flash('Connexion réussie !', 'success')
            return redirect(url_for('main.index'))
        else:
            flash('Email ou mot de passe incorrect.', 'danger')

    return render_template('login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Vous êtes déconnecté.", "info")
    return redirect(url_for('auth.login'))


@auth_bp.route('/confirm/<token>')
def confirm_email(token):
    email = confirm_token(token)
    if not email:
        flash("Le lien est invalide ou a expiré.", "danger")
        return redirect(url_for("main.index"))

    user = User.query.filter_by(email=email).first_or_404()
    if user.is_confirmed:
        flash("Compte déjà confirmé. Connecte-toi.", "info")
    else:
        user.is_confirmed = True
        db.session.commit()
        flash("Merci, ton email est confirmé ! Tu peux te connecter.", "success")
    return redirect(url_for("auth.login"))

@auth_bp.route('/test-users')
def test_users():
    users = User.query.all()  # Récupère tous les utilisateurs
    html = "<h2>Liste des utilisateurs :</h2><ul>"
    for user in users:
        html += f"<li>{user.username} | {user.email} | Confirmé : {'✅' if user.is_confirmed else '❌'}</li>"
    html += "</ul>"
    return html

@auth_bp.route('/force-confirm/<email>')
def force_confirm(email):
    user = User.query.filter_by(email=email).first()
    if user:
        user.is_confirmed = True
        db.session.commit()
        return f"{email} est maintenant confirmé ✅"
    return "Utilisateur non trouvé ❌"
