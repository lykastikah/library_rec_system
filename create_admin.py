# create_admin.py
from app import create_app, db
from app.models.user import User

app = create_app()

with app.app_context():
    print("Creating admin user...")
    
    # Check if admin exists
    existing = User.query.filter_by(username='admin').first()
    if existing:
        print("Admin user already exists!")
        print(f"Username: admin")
        print("To reset password, delete the user first")
        exit()
    
    # Create admin user
    admin = User()
    admin.username = 'admin'
    admin.email = 'admin@library.com'
    admin.full_name = 'System Administrator'
    admin.user_type = 'admin'
    admin.account_status = 'active'
    admin.set_password('admin123')
    
    db.session.add(admin)
    db.session.commit()
    
    print("="*60)
    print("✅ ADMIN USER CREATED!")
    print("="*60)
    print("Username: admin")
    print("Password: admin123")
    print("="*60)
    print("\nLogin at: http://127.0.0.1:5000/auth/login")
    print("Admin panel: http://127.0.0.1:5000/admin")