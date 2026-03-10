# app/routes/__init__.py
"""
Routes package - Contains all blueprint routes for the application
"""

from app.routes.main import main_bp
from app.routes.auth import auth_bp
from app.routes.borrowing import borrowing_bp
from app.routes.admin import admin_bp
from app.routes.ratings import ratings_bp

__all__ = [
    'main_bp',
    'auth_bp',
    'borrowing_bp',
    'admin_bp',
    'ratings_bp'
]