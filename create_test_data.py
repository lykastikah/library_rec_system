# create_test_data_v2.py
# Create test users with borrowing history (works with any books)

from app import create_app, db
from app.models.user import User
from app.models.book import Book
from app.models.borrowing import Borrowing
from datetime import datetime, timedelta
import random

app = create_app()

with app.app_context():
    print("="*60)
    print("CREATING TEST USERS WITH BORROWING DATA")
    print("="*60)
    
    # Get all available books
    all_books = Book.query.limit(100).all()
    
    if len(all_books) < 10:
        print("❌ ERROR: Not enough books in database!")
        exit(1)
    
    print(f"\n✓ Found {len(all_books)} books to work with")
    
    # Test user profiles
    test_users = [
        {
            'username': 'alice_reader',
            'email': 'alice@test.com',
            'full_name': 'Alice Johnson',
            'password': 'password123',
            'book_range': (0, 20)  # Will borrow from first 20 books
        },
        {
            'username': 'bob_scifi',
            'email': 'bob@test.com',
            'full_name': 'Bob Smith',
            'password': 'password123',
            'book_range': (10, 30)  # Overlaps with Alice
        },
        {
            'username': 'carol_history',
            'email': 'carol@test.com',
            'full_name': 'Carol Williams',
            'password': 'password123',
            'book_range': (20, 40)  # Overlaps with Bob
        },
        {
            'username': 'david_tech',
            'email': 'david@test.com',
            'full_name': 'David Brown',
            'password': 'password123',
            'book_range': (30, 50)  # Overlaps with Carol
        },
        {
            'username': 'emma_classics',
            'email': 'emma@test.com',
            'full_name': 'Emma Davis',
            'password': 'password123',
            'book_range': (15, 35)  # Overlaps with multiple users
        }
    ]
    
    print("\n[STEP 1] Creating test users...")