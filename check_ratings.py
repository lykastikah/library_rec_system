# check_ratings.py
from app import create_app, db
from app.models.rating import Rating
from app.models.user import User
from app.models.book import Book

app = create_app()

with app.app_context():
    print("="*60)
    print("CHECKING RATINGS")
    print("="*60)
    
    # Check if ratings table exists
    try:
        total_ratings = Rating.query.count()
        print(f"\n✓ Ratings table exists")
        print(f"✓ Total ratings: {total_ratings}")
        
        if total_ratings > 0:
            print(f"\nFirst 5 ratings:")
            ratings = Rating.query.limit(5).all()
            for r in ratings:
                print(f"  User: {r.user.username}, Book: {r.book.title}, Rating: {r.rating} stars")
        else:
            print("\n⚠ No ratings in database yet")
            print("\nTo add test ratings:")
            print("1. Login and borrow a book")
            print("2. Go to book detail page")
            print("3. Submit a rating")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nThe ratings table might not exist. Creating it...")
        
        # Try to create the table
        try:
            db.session.execute("""
                CREATE TABLE IF NOT EXISTS ratings (
                    rating_id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    book_id INT NOT NULL,
                    rating INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
                    review TEXT,
                    rating_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    helpful_count INT DEFAULT 0,
                    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                    FOREIGN KEY (book_id) REFERENCES books(book_id) ON DELETE CASCADE,
                    UNIQUE KEY unique_user_book_rating (user_id, book_id),
                    INDEX idx_user_id (user_id),
                    INDEX idx_book_id (book_id),
                    INDEX idx_rating (rating)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            db.session.commit()
            print("✓ Ratings table created!")
        except Exception as create_error:
            print(f"❌ Could not create table: {create_error}")