# app/models/feedback.py
from app import db
from datetime import datetime

class Feedback(db.Model):
    __tablename__ = 'feedback'
    
    feedback_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    recommendation_id = db.Column(db.Integer, db.ForeignKey('recommendations.recommendation_id'))
    rating = db.Column(db.Integer)
    comment = db.Column(db.Text)
    feedback_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships with lazy='select'
    user = db.relationship('User', foreign_keys=[user_id], lazy='select')
    recommendation = db.relationship('Recommendation', foreign_keys=[recommendation_id], lazy='select')
    
    def __repr__(self):
        return f'<Feedback {self.feedback_id}>'