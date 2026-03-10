# check_system.py
import os

files_to_check = {
    'app/__init__.py': 'csrf.init_app',
    'app/routes/borrowing.py': 'return_book',
    'app/routes/main.py': 'dashboard',
    'app/templates/dashboard.html': 'csrf_token',
    'app/templates/base.html': 'SmartLibrary',
    'app/models/borrowing.py': 'lazy=',
}

print("="*60)
print("CHECKING SYSTEM FILES")
print("="*60)

for filepath, keyword in files_to_check.items():
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            if keyword in content:
                print(f"✅ {filepath} - OK")
            else:
                print(f"⚠️  {filepath} - Missing '{keyword}'")
    else:
        print(f"❌ {filepath} - FILE NOT FOUND")

print("\n" + "="*60)
print("System check complete!")
print("="*60)