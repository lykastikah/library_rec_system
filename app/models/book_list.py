# app/models/book_list.py
from app import db
from datetime import datetime

class BookList(db.Model):
    __tablename__ = 'book_lists'
    
    list_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    is_public = db.Column(db.Boolean, default=False)
    created_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id], lazy='select')
    
    def __repr__(self):
        return f'<BookList {self.name}>'


class BookListItem(db.Model):
    __tablename__ = 'book_list_items'
    
    item_id = db.Column(db.Integer, primary_key=True)
    list_id = db.Column(db.Integer, db.ForeignKey('book_lists.list_id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.book_id'), nullable=False)
    added_date = db.Column(db.DateTime, default=datetime.utcnow)
    note = db.Column(db.Text)
    
    # Relationships
    book_list = db.relationship('BookList', foreign_keys=[list_id], lazy='select')
    book = db.relationship('Book', foreign_keys=[book_id], lazy='select')
    
    __table_args__ = (
        db.UniqueConstraint('list_id', 'book_id', name='unique_list_book'),
    )
    
    def __repr__(self):
        return f'<BookListItem {self.item_id}>'