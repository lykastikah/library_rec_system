# app/__init__.py
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf import CSRFProtect
from flask_mail import Mail
import os
from dotenv import load_dotenv

load_dotenv()

# ----------------- Extensions -----------------
db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
mail = Mail()

def create_app():
    app = Flask(__name__)

    # ----------------- Config -----------------
    app.config['SECRET_KEY'] = os.getenv(
        'SECRET_KEY', 'dev-secret-key-change-in-production'
    )
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL') or 'sqlite:///library.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # CSRF — disable expiry so long ISBN fetches don't invalidate the token
    app.config['WTF_CSRF_TIME_LIMIT']        = None
    app.config['WTF_CSRF_SSL_STRICT']        = False
    app.config['PERMANENT_SESSION_LIFETIME'] = 3600

    # ----------------- Flask-Mail Config -----------------
    app.config['MAIL_SERVER']         = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    app.config['MAIL_PORT']           = int(os.getenv('MAIL_PORT', 587))
    app.config['MAIL_USE_TLS']        = os.getenv('MAIL_USE_TLS', 'true').lower() == 'true'
    app.config['MAIL_USERNAME']       = os.getenv('MAIL_USERNAME')
    app.config['MAIL_PASSWORD']       = os.getenv('MAIL_PASSWORD')
    app.config['MAIL_DEFAULT_SENDER'] = (
        os.getenv('MAIL_SENDER_NAME', 'SmartLibrary'),
        os.getenv('MAIL_USERNAME', '')
    )

    # ----------------- Initialize Extensions -----------------
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)

    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'

    # ----------------- User Loader -----------------
    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return User.query.get(int(user_id))

    # ----------------- Blueprints -----------------
    from app.routes.main       import main_bp
    from app.routes.auth       import auth_bp
    from app.routes.borrowing  import borrowing_bp
    from app.routes.admin      import admin_bp
    from app.routes.ratings    import ratings_bp
    from app.routes.book_lists import book_lists_bp

    app.register_blueprint(main_bp,       url_prefix='/')
    app.register_blueprint(auth_bp,       url_prefix='/auth')
    app.register_blueprint(borrowing_bp,  url_prefix='/borrowing')
    app.register_blueprint(admin_bp,      url_prefix='/admin')
    app.register_blueprint(ratings_bp,    url_prefix='/ratings')
    app.register_blueprint(book_lists_bp, url_prefix='/lists')

    # ----------------- Debug: Print Routes -----------------
    print("Registered Routes:")
    for rule in app.url_map.iter_rules():
        print(rule)

    return app