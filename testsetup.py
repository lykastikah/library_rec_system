# test_setup.py
# Setup verification script for Library Recommendation System
# Database: library

import sys
import os
from dotenv import load_dotenv

print("=" * 60)
print("TESTING LIBRARY RECOMMENDATION SYSTEM SETUP")
print("Database: library")
print("=" * 60)

# Initialize tables variable to avoid reference errors
tables = []

# ---------------------------------------------------
# TEST 1: Python Packages
# ---------------------------------------------------
print("\n[TEST 1] Checking Python packages...")
try:
    import flask
    print(f"  ✓ Flask: {flask.__version__}")

    import sklearn
    print(f"  ✓ scikit-learn: {sklearn.__version__}")

    import numpy
    print(f"  ✓ NumPy: {numpy.__version__}")

    import pandas
    print(f"  ✓ Pandas: {pandas.__version__}")

    import pymysql
    print(f"  ✓ PyMySQL: {pymysql.__version__}")

    print("  ✓ All required packages are installed!")

except ImportError as e:
    print(f"  ✗ Package import failed: {e}")
    print("  → Run: pip install -r requirements.txt")
    sys.exit(1)


# ---------------------------------------------------
# TEST 2: Environment Variables
# ---------------------------------------------------
print("\n[TEST 2] Checking environment configuration...")
load_dotenv()

db_user = os.getenv('DB_USER')
db_password = os.getenv('DB_PASSWORD')
db_name = os.getenv('DB_NAME')
db_host = os.getenv('DB_HOST')
db_port = os.getenv('DB_PORT')
database_url = os.getenv('DATABASE_URL')

if db_user and db_password and db_name:
    print(f"  ✓ Database User: {db_user}")
    print(f"  ✓ Database Name: {db_name}")
    print(f"  ✓ Database Host: {db_host}")
    print(f"  ✓ Database Port: {db_port}")
    print("  ✓ Environment variables loaded successfully!")

    if db_name == 'library':
        print("  ✓ Database name is correct: 'library'")
    else:
        print(f"  ⚠ Warning: Database name is '{db_name}', expected 'library'")

    if database_url and 'library' in database_url:
        print("  ✓ DATABASE_URL contains 'library'")
    else:
        print("  ⚠ Warning: DATABASE_URL does not contain 'library'")

else:
    print("  ✗ Environment variables not loaded properly")
    print("  → Ensure .env file exists and contains DB_USER, DB_PASSWORD, DB_NAME")
    sys.exit(1)


# ---------------------------------------------------
# TEST 3: Database Connection (Using PyMySQL)
# ---------------------------------------------------
print("\n[TEST 3] Testing database connection...")
try:
    import pymysql

    connection = pymysql.connect(
        host=db_host,
        port=int(db_port) if db_port else 3306,
        user=db_user,
        password=db_password,
        database=db_name
    )

    print(f"  ✓ Connected to MySQL database: '{db_name}'")

    cursor = connection.cursor()
    cursor.execute("SHOW TABLES")
    tables = cursor.fetchall()

    print(f"  ✓ Found {len(tables)} tables")

    expected_tables = [
        'users',
        'books',
        'borrowing',
        'recommendations',
        'feedback',
        'system_config'
    ]

    found_tables = [table[0] for table in tables]

    for table in found_tables:
        if table in expected_tables:
            print(f"    ✓ {table}")
        else:
            print(f"    ? {table} (unexpected)")

    missing_tables = [t for t in expected_tables if t not in found_tables]

    if missing_tables:
        print(f"  ⚠ Missing tables: {', '.join(missing_tables)}")
        print("  → Load schema.sql into the 'library' database")
    else:
        print("  ✓ All 6 required tables exist!")

    # Sample query test
    cursor.execute("SELECT COUNT(*) FROM system_config")
    config_count = cursor.fetchone()[0]
    print(f"  ✓ system_config table accessible ({config_count} records)")

    cursor.close()
    connection.close()

except pymysql.MySQLError as e:
    print(f"  ✗ Database connection failed: {e}")
    print("\nTroubleshooting:")
    print("  → Ensure database 'library' exists")
    print("  → Verify credentials in .env")
    print("  → Make sure MySQL service is running")
    print(f"  → Confirm user '{db_user}' has access")
    sys.exit(1)

except Exception as e:
    print(f"  ✗ Unexpected error: {e}")
    sys.exit(1)


# ---------------------------------------------------
# TEST 4: Project Structure
# ---------------------------------------------------
print("\n[TEST 4] Checking project structure...")
required_folders = ['app', 'tests', 'data', 'database', 'venv']
missing_folders = []

for folder in required_folders:
    if os.path.exists(folder):
        print(f"  ✓ Folder exists: {folder}/")
    else:
        print(f"  ✗ Missing folder: {folder}/")
        missing_folders.append(folder)

if missing_folders:
    print(f"  → Create missing folders: {', '.join(missing_folders)}")
else:
    print("  ✓ All required folders exist!")

if os.path.exists('.env'):
    print("  ✓ .env file exists")
else:
    print("  ✗ Missing .env file in project root")


# ---------------------------------------------------
# TEST 5: KNN Configuration
# ---------------------------------------------------
print("\n[TEST 5] Checking KNN configuration...")
knn_k = os.getenv('KNN_K_VALUE')
rec_count = os.getenv('RECOMMENDATIONS_COUNT')

if knn_k and rec_count:
    print(f"  ✓ KNN_K_VALUE: {knn_k}")
    print(f"  ✓ RECOMMENDATIONS_COUNT: {rec_count}")
else:
    print("  ⚠ KNN configuration missing in .env")


# ---------------------------------------------------
# FINAL SUMMARY
# ---------------------------------------------------
print("\n" + "=" * 60)

if not missing_folders and len(tables) >= 5:
    print("✅ SUCCESS! Your development environment is ready!")
    print("=" * 60)
    print("\nConfiguration Summary:")
    print(f"  • Database: {db_name}")
    print(f"  • User: {db_user}")
    print(f"  • Tables Found: {len(tables)}")
    print("  • Python packages: Installed")
    print("  • Project structure: Complete")
    print("\nNext Steps:")
    print("  1. Build Flask application structure")
    print("  2. Create SQLAlchemy models")
    print("  3. Implement KNN recommender logic")
    print("\nYou're all set to start coding! 🚀")

else:
    print("⚠️  Setup incomplete - please fix issues above")

    if missing_folders:
        print(f"\nMissing folders: {', '.join(missing_folders)}")

    if len(tables) < 6:
        print(f"\nDatabase issue: Only {len(tables)} tables found (expected 6)")
        print("Load schema.sql into the 'library' database")

print("=" * 60)
