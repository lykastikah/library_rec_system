# migrate_csv_ratings.py
# Convert ratings from CSV import into the ratings table

import pandas as pd
from app import create_app, db
from app.models.rating import Rating
from app.models.user import User
from app.models.book import Book
from app.models.borrowing import Borrowing
import sys

app = create_app()

def migrate_ratings_from_csv(csv_file):
    """
    Read the CSV file and create ratings in the database
    
    Expected formats:
    - username, book_title_1, rating_1, book_title_2, rating_2, ...
    - username, book_title, rating (one per row)
    - username, books (comma-separated), ratings (comma-separated)
    """
    
    print("="*60)
    print("MIGRATING RATINGS FROM CSV TO DATABASE")
    print("="*60)
    
    with app.app_context():
        try:
            # Read CSV
            print(f"\nReading CSV: {csv_file}")
            df = pd.read_csv(csv_file)
            
            print(f"✓ Loaded {len(df)} rows")
            print(f"✓ Columns: {list(df.columns)}")
            
            # Show first row
            if len(df) > 0:
                print(f"\nFirst row example:")
                print(df.iloc[0])
            
            # Detect format
            print("\n" + "="*60)
            print("What format is your data in?")
            print("="*60)
            print("1. Alternating columns: username, book1, rating1, book2, rating2, ...")
            print("2. Three columns per row: username, book_title, rating")
            print("3. CSV format: username, books (comma-sep), ratings (comma-sep)")
            
            format_choice = input("\nEnter choice (1/2/3): ").strip()
            
            username_col = input("Username column name (press Enter if 'username'): ").strip() or 'username'
            
            # Get all books for matching
            all_books = {book.title.lower(): book for book in Book.query.all()}
            print(f"\n✓ Loaded {len(all_books)} books from database")
            
            ratings_created = 0
            ratings_updated = 0
            books_not_found = set()
            
            if format_choice == '1':
                # Format 1: Alternating book/rating columns
                print("\nProcessing format: Alternating book and rating columns...")
                
                for idx, row in df.iterrows():
                    username = str(row[username_col]).strip()
                    
                    if pd.isna(username):
                        continue
                    
                    user = User.query.filter_by(username=username).first()
                    if not user:
                        print(f"⚠ User not found: {username}")
                        continue
                    
                    # Process alternating book/rating columns
                    cols = [col for col in df.columns if col != username_col]
                    
                    for i in range(0, len(cols), 2):
                        if i+1 < len(cols):
                            book_col = cols[i]
                            rating_col = cols[i+1]
                            
                            book_title = str(row[book_col]).strip()
                            rating_value = row[rating_col]
                            
                            if pd.isna(book_title) or pd.isna(rating_value) or book_title.lower() == 'nan':
                                continue
                            
                            # Find book
                            book = all_books.get(book_title.lower())
                            
                            if not book:
                                # Try partial match
                                for title, book_obj in all_books.items():
                                    if book_title.lower() in title or title in book_title.lower():
                                        book = book_obj
                                        break
                            
                            if book:
                                # Convert rating to int (1-5)
                                try:
                                    rating_int = int(float(rating_value))
                                    if rating_int < 1 or rating_int > 5:
                                        continue
                                except:
                                    continue
                                
                                # Check if rating exists
                                existing = Rating.query.filter_by(
                                    user_id=user.user_id,
                                    book_id=book.book_id
                                ).first()
                                
                                if existing:
                                    existing.rating = rating_int
                                    ratings_updated += 1
                                else:
                                    rating = Rating(
                                        user_id=user.user_id,
                                        book_id=book.book_id,
                                        rating=rating_int
                                    )
                                    db.session.add(rating)
                                    ratings_created += 1
                            else:
                                books_not_found.add(book_title)
                    
                    if idx % 10 == 0:
                        db.session.commit()
                        print(f"  Processed {idx + 1} users...")
            
            elif format_choice == '2':
                # Format 2: One book per row
                print("\nProcessing format: One book per row...")
                
                book_col = input("Book title column name: ").strip()
                rating_col = input("Rating column name: ").strip()
                
                for idx, row in df.iterrows():
                    username = str(row[username_col]).strip()
                    book_title = str(row[book_col]).strip()
                    rating_value = row[rating_col]
                    
                    if pd.isna(username) or pd.isna(book_title) or pd.isna(rating_value):
                        continue
                    
                    user = User.query.filter_by(username=username).first()
                    if not user:
                        continue
                    
                    book = all_books.get(book_title.lower())
                    
                    if book:
                        try:
                            rating_int = int(float(rating_value))
                            if rating_int < 1 or rating_int > 5:
                                continue
                        except:
                            continue
                        
                        existing = Rating.query.filter_by(
                            user_id=user.user_id,
                            book_id=book.book_id
                        ).first()
                        
                        if existing:
                            existing.rating = rating_int
                            ratings_updated += 1
                        else:
                            rating = Rating(
                                user_id=user.user_id,
                                book_id=book.book_id,
                                rating=rating_int
                            )
                            db.session.add(rating)
                            ratings_created += 1
                    else:
                        books_not_found.add(book_title)
                    
                    if idx % 50 == 0:
                        db.session.commit()
                        print(f"  Processed {idx + 1} rows...")
            
            elif format_choice == '3':
                # Format 3: Comma-separated values
                print("\nProcessing format: Comma-separated books and ratings...")
                
                books_col = input("Books column name: ").strip()
                ratings_col = input("Ratings column name: ").strip()
                
                for idx, row in df.iterrows():
                    username = str(row[username_col]).strip()
                    books_str = str(row[books_col]).strip()
                    ratings_str = str(row[ratings_col]).strip()
                    
                    if pd.isna(username) or pd.isna(books_str) or pd.isna(ratings_str):
                        continue
                    
                    user = User.query.filter_by(username=username).first()
                    if not user:
                        continue
                    
                    book_titles = [b.strip() for b in books_str.split(',')]
                    rating_values = [r.strip() for r in ratings_str.split(',')]
                    
                    for book_title, rating_value in zip(book_titles, rating_values):
                        if not book_title or not rating_value:
                            continue
                        
                        book = all_books.get(book_title.lower())
                        
                        if book:
                            try:
                                rating_int = int(float(rating_value))
                                if rating_int < 1 or rating_int > 5:
                                    continue
                            except:
                                continue
                            
                            existing = Rating.query.filter_by(
                                user_id=user.user_id,
                                book_id=book.book_id
                            ).first()
                            
                            if existing:
                                existing.rating = rating_int
                                ratings_updated += 1
                            else:
                                rating = Rating(
                                    user_id=user.user_id,
                                    book_id=book.book_id,
                                    rating=rating_int
                                )
                                db.session.add(rating)
                                ratings_created += 1
                        else:
                            books_not_found.add(book_title)
                    
                    if idx % 10 == 0:
                        db.session.commit()
                        print(f"  Processed {idx + 1} users...")
            
            # Final commit
            db.session.commit()
            
            # Summary
            print("\n" + "="*60)
            print("MIGRATION COMPLETE!")
            print("="*60)
            print(f"✅ Ratings created: {ratings_created}")
            print(f"✅ Ratings updated: {ratings_updated}")
            print(f"✅ Total in database: {Rating.query.count()}")
            
            if books_not_found:
                print(f"\n⚠ Books not found: {len(books_not_found)}")
                print("First 10 missing books:")
                for book in list(books_not_found)[:10]:
                    print(f"  - {book}")
            
            print("="*60)
            print("\n🎉 Ratings migrated! Now view books to see ratings.")
            
        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            import traceback
            traceback.print_exc()
            db.session.rollback()

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python migrate_csv_ratings.py <csv_file>")
        print("\nExample:")
        print("  python migrate_csv_ratings.py data/users_150.csv")
        sys.exit(1)
    
    csv_file = sys.argv[1]
    migrate_ratings_from_csv(csv_file)