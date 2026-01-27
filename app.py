from flask import Flask
from config import Config
from models import db, User
from routes import register_blueprints
from flask_login import LoginManager
from flask_mail import Mail
from flask_migrate import Migrate

# Initialisation des extensions (hors contexte app)
mail = Mail()
login_manager = LoginManager()
migrate = Migrate()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialisation des extensions avec app
    db.init_app(app)
    mail.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    # Configuration de Flask-Login
    login_manager.login_view = "auth.login"

    # Enregistrement des routes
    register_blueprints(app)

    return app

app = create_app()

# Définition du loader pour Flask-Login
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Créer les tables à la première exécution
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
