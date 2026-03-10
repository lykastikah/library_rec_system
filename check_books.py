# check_books.py
from app import create_app, db
from app.models.book import Book

app = create_app()

with app.app_context():
    total = Book.query.count()
    print("="*60)
    print(f"📚 TOTAL BOOKS IN DATABASE: {total}")
    print("="*60)
    
    print("\n🔝 First 10 books:")
    for book in Book.query.limit(10).all():
        print(f"\n{book.book_id}. {book.title}")
        print(f"   Author: {book.author}")
        if book.genre:
            print(f"   Genre: {book.genre}")
        if book.publication_year:
            print(f"   Year: {book.publication_year}")
    
    # Genre statistics
    print("\n" + "="*60)
    print("📊 GENRE DISTRIBUTION:")
    print("="*60)
    
    genres = db.session.query(
        Book.genre, 
        db.func.count(Book.book_id)
    ).group_by(Book.genre).order_by(
        db.func.count(Book.book_id).desc()
    ).limit(10).all()
    
    for genre, count in genres:
        if genre:
            print(f"  {genre}: {count} books")
    
    print("\n" + "="*60)