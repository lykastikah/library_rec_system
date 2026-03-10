# app/services/__init__.py
"""
Services package - Contains business logic and algorithms
"""

from app.services.knn_recommender import KNNRecommender
from app.services.openlibrary_service import OpenLibraryService

__all__ = [
    'KNNRecommender',
    'OpenLibraryService'
]