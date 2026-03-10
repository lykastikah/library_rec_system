# app/models/__init__.py
"""
Models package - Contains all database models
"""

from app.models.user import User
from app.models.book import Book
from app.models.borrowing import Borrowing
from app.models.recommendation import Recommendation
from app.models.rating import Rating
from app.models.feedback import Feedback

__all__ = [
    'User',
    'Book', 
    'Borrowing',
    'Recommendation',
    'Rating',
    'Feedback'
]