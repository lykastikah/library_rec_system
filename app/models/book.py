# app/models/book.py
from app import db


class Book(db.Model):
    __tablename__ = 'books'

    book_id = db.Column(db.Integer, primary_key=True)
    isbn = db.Column(db.String(20), unique=True)
    title = db.Column(db.String(255), nullable=False, index=True)
    author = db.Column(db.String(255), index=True)
    publication_year = db.Column(db.Integer)
    publisher = db.Column(db.String(100))
    genre = db.Column(db.String(50), index=True)
    subject_classification = db.Column(db.String(100))
    description = db.Column(db.Text)
    cover_image_url = db.Column(db.String(255))
    total_copies = db.Column(db.Integer, default=1)
    available_copies = db.Column(db.Integer, default=1)

    def is_available(self):
        return self.available_copies > 0

    def borrow(self):
        if self.available_copies > 0:
            self.available_copies -= 1
            return True
        return False

    def return_book(self):
        if self.available_copies < self.total_copies:
            self.available_copies += 1
            return True
        return False

    def __repr__(self):
        return f"<Book {self.book_id}: {self.title}>"