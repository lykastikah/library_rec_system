# delete_test_users.py
from app import create_app, db
from app.models.user import User
from app.models.borrowing import Borrowing

app = create_app()

with app.app_context():
    print("="*60)
    print("DELETING TEST USERS")
    print("="*60)
    
    test_usernames = [
        'alice_reader',
        'bob_scifi', 
        'carol_history',
        'david_tech',
        'emma_classics'
    ]
    
    for username in test_usernames:
        user = User.query.filter_by(username=username).first()
        
        if user:
            # Delete borrowings first
            borrowings = Borrowing.query.filter_by(user_id=user.user_id).all()
            for b in borrowings:
                db.session.delete(b)
            
            # Delete user
            db.session.delete(user)
            db.session.commit()
            
            print(f"✓ Deleted {username}")
        else:
            print(f"- {username} not found")
    
    print("\n✅ Test users deleted!")