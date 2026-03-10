# app/models/rating.py
from app import db
from datetime import datetime

class Rating(db.Model):
    __tablename__ = 'ratings'
    
    rating_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.book_id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    review = db.Column(db.Text)
    rating_date = db.Column(db.DateTime, default=datetime.utcnow)
    helpful_count = db.Column(db.Integer, default=0)
    
    # Relationships with lazy='select'
    user = db.relationship('User', foreign_keys=[user_id], lazy='select')
    book = db.relationship('Book', foreign_keys=[book_id], lazy='select')
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'book_id', name='unique_user_book_rating'),
    )
    
    def __repr__(self):
        return f'<Rating {self.rating_id}>'