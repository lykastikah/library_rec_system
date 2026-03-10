# app/models/user.py
from app import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    user_id           = db.Column(db.Integer, primary_key=True)
    username          = db.Column(db.String(50), unique=True, nullable=False)
    password_hash     = db.Column(db.String(255), nullable=False)
    email             = db.Column(db.String(100), unique=True, nullable=False)
    full_name         = db.Column(db.String(100))
    user_type         = db.Column(db.String(20), default='patron')
    account_status    = db.Column(db.String(20), default='active')
    registration_date = db.Column(db.DateTime, default=datetime.utcnow)
    email_verified    = db.Column(db.Boolean, default=False, nullable=False)

    def get_id(self):
        return str(self.user_id)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.user_type == 'admin'

    def __repr__(self):
        return f"<User {self.username}>"