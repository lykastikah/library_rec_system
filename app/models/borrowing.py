from app import db
from datetime import datetime, timedelta

class Borrowing(db.Model):
    __tablename__ = 'borrowing'
    
    borrowing_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.book_id'), nullable=False)
    borrow_date = db.Column(db.Date, default=lambda: datetime.utcnow().date())
    due_date = db.Column(db.Date)
    return_date = db.Column(db.Date)
    status = db.Column(db.String(20), default='borrowed')
    renewal_count = db.Column(db.Integer, default=0)
    loan_period_days = db.Column(db.Integer, default=14)
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id], lazy='select')
    book = db.relationship('Book', foreign_keys=[book_id], lazy='select')
    
    def __init__(self, user_id, book_id, loan_period_days=14):
        self.user_id = user_id
        self.book_id = book_id
        self.loan_period_days = loan_period_days
        self.borrow_date = datetime.utcnow().date()
        self.due_date = self.borrow_date + timedelta(days=loan_period_days)
        self.status = 'borrowed'
    
    def __repr__(self):
        return f'<Borrowing {self.borrowing_id}>'