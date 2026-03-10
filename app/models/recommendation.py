# app/models/recommendation.py
from app import db
from datetime import datetime

class Recommendation(db.Model):
    __tablename__ = 'recommendations'
    
    recommendation_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.book_id'), nullable=False)
    score = db.Column(db.Float, nullable=False)
    generation_timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    accepted = db.Column(db.Boolean, default=False)
    
    # Relationships with lazy='select'
    user = db.relationship('User', foreign_keys=[user_id], lazy='select')
    book = db.relationship('Book', foreign_keys=[book_id], lazy='select')
    
    def __repr__(self):
        return f'<Recommendation {self.recommendation_id}>'