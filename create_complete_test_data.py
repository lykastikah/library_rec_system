# create_complete_test_data.py
from app import create_app, db
from app.models.user import User
from app.models.book import Book
from app.models.borrowing import Borrowing
from datetime import datetime, timedelta
import random

app = create_app()

with app.app_context():
    print("="*60)
    print("CREATING COMPLETE TEST DATA")
    print("="*60)
    
    # STEP 1: Create users
    print("\n[STEP 1] Creating users...")
    
    users_data = [
        ('alice_reader', 'alice@test.com', 'Alice Johnson'),
        ('bob_scifi', 'bob@test.com', 'Bob Smith'),
        ('carol_history', 'carol@test.com', 'Carol Williams'),
        ('david_tech', 'david@test.com', 'David Brown'),
        ('emma_classics', 'emma@test.com', 'Emma Davis')
    ]
    
    created_users = []
    
    for username, email, full_name in users_data:
        user = User()
        user.username = username
        user.email = email
        user.full_name = full_name
        user.user_type = 'patron'
        user.account_status = 'active'
        user.set_password('password123')
        
        db.session.add(user)
        created_users.append(user)
        print(f"  ✓ Created {username}")
    
    db.session.commit()
    print(f"\n✅ Created {len(created_users)} users")
    
    # STEP 2: Get books
    print("\n[STEP 2] Getting books from database...")
    books = Book.query.limit(100).all()
    print(f"  ✓ Found {len(books)} books")
    
    if len(books) < 20:
        print("❌ ERROR: Not enough books in database!")
        exit(1)
    
    # STEP 3: Create borrowings
    print("\n[STEP 3] Creating borrowing records...")
    
    total_borrowings = 0
    
    for i, user in enumerate(created_users):
        print(f"\n  Creating for {user.username}...")
        
        # Each user gets different books with some overlap
        start_idx = i * 10
        end_idx = start_idx + 20
        user_books = books[start_idx:end_idx]
        
        # Pick 8 random books from their range
        selected_books = random.sample(user_books, min(8, len(user_books)))
        
        for book in selected_books:
            # Random date in past
            days_ago = random.randint(5, 90)
            borrow_date = datetime.utcnow().date() - timedelta(days=days_ago)
            
            # Create borrowing
            borrowing = Borrowing(
                user_id=user.user_id,
                book_id=book.book_id,
                loan_period_days=14
            )
            borrowing.borrow_date = borrow_date
            borrowing.due_date = borrow_date + timedelta(days=14)
            
            # 75% are returned
            if random.random() < 0.75:
                return_days = random.randint(3, 14)
                borrowing.return_date = borrow_date + timedelta(days=return_days)
                borrowing.status = 'returned'
            else:
                borrowing.status = 'borrowed'
            
            db.session.add(borrowing)
            total_borrowings += 1
        
        db.session.commit()
        
        # Verify
        count = Borrowing.query.filter_by(user_id=user.user_id).count()
        print(f"    ✓ Created {count} borrowings")
    
    # SUMMARY
    print("\n" + "="*60)
    print("✅ TEST DATA CREATED SUCCESSFULLY!")
    print("="*60)
    print(f"\n📊 Summary:")
    print(f"  Users: {len(created_users)}")
    print(f"  Total borrowings: {total_borrowings}")
    print(f"  Average per user: {total_borrowings / len(created_users):.1f}")
    
    print(f"\n🔐 Login info:")
    print(f"  Password: password123")
    print(f"\n👥 Users:")
    for username, email, full_name in users_data:
        print(f"  • {username} - {full_name}")
    
    print("\n" + "="*60)