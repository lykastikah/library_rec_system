# check_borrowings.py
from app import create_app, db
from app.models.user import User
from app.models.borrowing import Borrowing

app = create_app()

with app.app_context():
    print("="*60)
    print("CHECKING BORROWING DATA")
    print("="*60)
    
    users = User.query.all()
    
    print(f"\nTotal users: {len(users)}")
    print(f"Total borrowings: {Borrowing.query.count()}\n")
    
    for user in users:
        borrowings = Borrowing.query.filter_by(user_id=user.user_id).all()
        
        if borrowings:
            print(f"\n{user.full_name} ({user.username}):")
            print(f"  Total: {len(borrowings)} borrowings")
            
            for b in borrowings[:3]:  # Show first 3
                status = "✓ Returned" if b.status == 'returned' else "📖 Borrowed"
                print(f"    {status}: {b.book.title[:50]}")
            
            if len(borrowings) > 3:
                print(f"    ... and {len(borrowings) - 3} more")
        else:
            print(f"\n{user.username}: ❌ NO BORROWINGS")