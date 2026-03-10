# import_users_ratings.py
# Import 150 users with their borrowing history and ratings

import pandas as pd
from app import create_app, db
from app.models.user import User
from app.models.book import Book
from app.models.borrowing import Borrowing
from datetime import datetime, timedelta
import random
import sys

app = create_app()

def import_users_and_ratings(csv_file):
    """
    Import users with their borrowing history and ratings
    
    Expected CSV format:
    - username, books_borrowed, ratings
    OR
    - username, book_title_1, rating_1, book_title_2, rating_2, ...
    OR any other format (we'll adapt!)
    """
    
    print("="*60)
    print("IMPORTING 150 USERS WITH BORROWING HISTORY")
    print("="*60)
    
    with app.app_context():
        try:
            # Read CSV
            print(f"\nReading CSV: {csv_file}")
            df = pd.read_csv(csv_file)
            
            print(f"✓ Loaded {len(df)} rows")
            print(f"✓ Columns: {list(df.columns)}")
            
            # Show first row as example
            if len(df) > 0:
                print(f"\nFirst row example:")
                print(df.iloc[0])
            
            # Ask user to confirm column names
            print("\n" + "="*60)
            print("COLUMN MAPPING")
            print("="*60)
            print("Please tell me which columns contain:")
            
            username_col = input("Username column name (press Enter if 'username'): ").strip() or 'username'
            
            # Detect format
            print("\nWhat format is your data in?")
            print("1. Each row has: username, book1, book2, book3, ... (multiple book columns)")
            print("2. Each row has: username, book_title, rating (one book per row)")
            print("3. Each row has: username, books_borrowed (comma-separated), ratings (comma-separated)")
            
            format_choice = input("Enter choice (1/2/3): ").strip()
            
            users_created = 0
            borrowings_created = 0
            books_not_found = set()
            
            # Get all existing books for faster lookup
            all_books = {book.title.lower(): book for book in Book.query.all()}
            print(f"\n✓ Loaded {len(all_books)} books from database")
            
            if format_choice == '1':
                # Format 1: Multiple book columns per row
                print("\nProcessing format: Multiple books per row...")
                
                for idx, row in df.iterrows():
                    username = str(row[username_col]).strip()
                    
                    if pd.isna(username) or not username:
                        continue
                    
                    # Create user if doesn't exist
                    user = User.query.filter_by(username=username).first()
                    if not user:
                        user = User()
                        user.username = username
                        user.email = f"{username}@library.com"
                        user.full_name = username.replace('_', ' ').title()
                        user.user_type = 'patron'
                        user.account_status = 'active'
                        user.set_password('password123')
                        
                        db.session.add(user)
                        db.session.commit()
                        users_created += 1
                        print(f"✓ Created user: {username}")
                    
                    # Process all book columns
                    book_cols = [col for col in df.columns if col != username_col]
                    
                    for book_col in book_cols:
                        book_title = str(row[book_col]).strip()
                        
                        if pd.isna(book_title) or not book_title or book_title.lower() == 'nan':
                            continue
                        
                        # Find book (fuzzy match)
                        book = all_books.get(book_title.lower())
                        
                        if not book:
                            # Try partial match
                            for title, book_obj in all_books.items():
                                if book_title.lower() in title or title in book_title.lower():
                                    book = book_obj
                                    break
                        
                        if book:
                            # Check if already borrowed
                            existing = Borrowing.query.filter_by(
                                user_id=user.user_id,
                                book_id=book.book_id
                            ).first()
                            
                            if not existing:
                                # Create borrowing
                                days_ago = random.randint(1, 90)
                                borrow_date = datetime.utcnow().date() - timedelta(days=days_ago)
                                
                                borrowing = Borrowing(
                                    user_id=user.user_id,
                                    book_id=book.book_id,
                                    loan_period_days=14
                                )
                                borrowing.borrow_date = borrow_date
                                borrowing.due_date = borrow_date + timedelta(days=14)
                                
                                # 80% returned
                                if random.random() < 0.8:
                                    borrowing.return_date = borrow_date + timedelta(days=random.randint(3, 14))
                                    borrowing.status = 'returned'
                                
                                db.session.add(borrowing)
                                borrowings_created += 1
                        else:
                            books_not_found.add(book_title)
                    
                    # Commit after each user
                    if idx % 10 == 0:
                        db.session.commit()
                        print(f"  Processed {idx + 1} users...")
            
            elif format_choice == '2':
                # Format 2: One book per row
                print("\nProcessing format: One book per row...")
                
                book_col = input("Book title column name: ").strip()
                rating_col = input("Rating column name (optional, press Enter to skip): ").strip()
                
                for idx, row in df.iterrows():
                    username = str(row[username_col]).strip()
                    book_title = str(row[book_col]).strip()
                    
                    if pd.isna(username) or pd.isna(book_title):
                        continue
                    
                    # Create user if doesn't exist
                    user = User.query.filter_by(username=username).first()
                    if not user:
                        user = User()
                        user.username = username
                        user.email = f"{username}@library.com"
                        user.full_name = username.replace('_', ' ').title()
                        user.user_type = 'patron'
                        user.account_status = 'active'
                        user.set_password('password123')
                        
                        db.session.add(user)
                        db.session.commit()
                        users_created += 1
                    
                    # Find book
                    book = all_books.get(book_title.lower())
                    
                    if book:
                        # Check if already borrowed
                        existing = Borrowing.query.filter_by(
                            user_id=user.user_id,
                            book_id=book.book_id
                        ).first()
                        
                        if not existing:
                            # Create borrowing
                            days_ago = random.randint(1, 90)
                            borrow_date = datetime.utcnow().date() - timedelta(days=days_ago)
                            
                            borrowing = Borrowing(
                                user_id=user.user_id,
                                book_id=book.book_id,
                                loan_period_days=14
                            )
                            borrowing.borrow_date = borrow_date
                            borrowing.due_date = borrow_date + timedelta(days=14)
                            borrowing.return_date = borrow_date + timedelta(days=random.randint(3, 14))
                            borrowing.status = 'returned'
                            
                            db.session.add(borrowing)
                            borrowings_created += 1
                    else:
                        books_not_found.add(book_title)
                    
                    if idx % 50 == 0:
                        db.session.commit()
                        print(f"  Processed {idx + 1} rows...")
            
            elif format_choice == '3':
                # Format 3: Comma-separated books and ratings
                print("\nProcessing format: Comma-separated values...")
                
                books_col = input("Books column name (comma-separated): ").strip()
                ratings_col = input("Ratings column name (comma-separated, optional): ").strip()
                
                for idx, row in df.iterrows():
                    username = str(row[username_col]).strip()
                    books_str = str(row[books_col]).strip()
                    
                    if pd.isna(username) or pd.isna(books_str):
                        continue
                    
                    # Create user
                    user = User.query.filter_by(username=username).first()
                    if not user:
                        user = User()
                        user.username = username
                        user.email = f"{username}@library.com"
                        user.full_name = username.replace('_', ' ').title()
                        user.user_type = 'patron'
                        user.account_status = 'active'
                        user.set_password('password123')
                        
                        db.session.add(user)
                        db.session.commit()
                        users_created += 1
                    
                    # Split books
                    book_titles = [b.strip() for b in books_str.split(',')]
                    
                    for book_title in book_titles:
                        if not book_title:
                            continue
                        
                        book = all_books.get(book_title.lower())
                        
                        if book:
                            existing = Borrowing.query.filter_by(
                                user_id=user.user_id,
                                book_id=book.book_id
                            ).first()
                            
                            if not existing:
                                days_ago = random.randint(1, 90)
                                borrow_date = datetime.utcnow().date() - timedelta(days=days_ago)
                                
                                borrowing = Borrowing(
                                    user_id=user.user_id,
                                    book_id=book.book_id,
                                    loan_period_days=14
                                )
                                borrowing.borrow_date = borrow_date
                                borrowing.due_date = borrow_date + timedelta(days=14)
                                borrowing.return_date = borrow_date + timedelta(days=random.randint(3, 14))
                                borrowing.status = 'returned'
                                
                                db.session.add(borrowing)
                                borrowings_created += 1
                        else:
                            books_not_found.add(book_title)
                
                    if idx % 10 == 0:
                        db.session.commit()
                        print(f"  Processed {idx + 1} users...")
            
            # Final commit
            db.session.commit()
            
            # Summary
            print("\n" + "="*60)
            print("IMPORT COMPLETE!")
            print("="*60)
            print(f"✅ Users created: {users_created}")
            print(f"✅ Borrowings created: {borrowings_created}")
            print(f"✅ Total users in database: {User.query.count()}")
            print(f"✅ Total borrowings in database: {Borrowing.query.count()}")
            
            if books_not_found:
                print(f"\n⚠ Books not found: {len(books_not_found)}")
                print("First 10 missing books:")
                for book in list(books_not_found)[:10]:
                    print(f"  - {book}")
            
            print("="*60)
            print("\n🎉 Ready to train KNN with enhanced dataset!")
            print("Run: python train_recommender.py")
            
        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            import traceback
            traceback.print_exc()
            db.session.rollback()

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python import_users_ratings.py <csv_file>")
        print("\nExample:")
        print("  python import_users_ratings.py data/users_150.csv")
        sys.exit(1)
    
    csv_file = sys.argv[1]
    import_users_and_ratings(csv_file)