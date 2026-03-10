# test_setup.py
# Setup verification script for Library Recommendation System
# Database: library

import sys
import os
from dotenv import load_dotenv

print("="*60)
print("TESTING LIBRARY RECOMMENDATION SYSTEM SETUP")
print("Database: library")
print("="*60)

# Test 1: Python packages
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
    
    import mysql.connector
    print("  ✓ mysql-connector-python installed")

    print("  ✓ All required packages are installed!")
    
except ImportError as e:
    print(f"  ✗ Package import failed: {e}")
    print("  → Run: pip install -r requirements.txt")
    sys.exit(1)

# Test 2: Environment variables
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
    print(f"  ✓ Environment variables loaded successfully!")
    
    # Verify database name is 'library'
    if db_name == 'library':
        print(f"  ✓ Database name is correct: 'library'")
    else:
        print(f"  ⚠ Warning: Database name is '{db_name}', expected 'library'")
        print(f"  → Update DB_NAME=library in your .env file")
        
    # Verify DATABASE_URL contains 'library'
    if database_url and 'library' in database_url:
        print(f"  ✓ Database URL is correct (contains 'library')")
    else:
        print(f"  ⚠ Warning: DATABASE_URL doesn't contain 'library'")
        print(f"  → Update DATABASE_URL in your .env file")
        
else:
    print("  ✗ Environment variables not loaded properly")
    print("  → Check that .env file exists in project root")
    print("  → Verify .env file contains DB_USER, DB_PASSWORD, DB_NAME")
    sys.exit(1)

# Test 3: Database connection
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
    
    print(f"  ✓ Found {len(tables)} tables:")
    
    expected_tables = ['users', 'books', 'borrowing', 'recommendations', 'feedback', 'system_config']
    found_tables = [table[0] for table in tables]
    
    for table in found_tables:
        if table in expected_tables:
            print(f"    ✓ {table}")
        else:
            print(f"    ? {table} (unexpected)")
    
    # Check for missing tables
    missing_tables = [t for t in expected_tables if t not in found_tables]
    if missing_tables:
        print(f"  ⚠ Missing tables: {', '.join(missing_tables)}")
        print(f"  → Load the schema.sql file into database 'libary'")
    else:
        print(f"  ✓ All 6 required tables exist!")
    
    # Test a simple query
    cursor.execute("SELECT COUNT(*) FROM system_config")
    config_count = cursor.fetchone()[0]
    print(f"  ✓ Sample query successful (system_config has {config_count} records)")
    
    cursor.close()
    connection.close()
    
    if len(tables) < 6:
        print(f"  ⚠ Warning: Expected 6 tables, found {len(tables)}")
        print(f"  → Make sure you loaded the complete schema.sql file")
        
except mysql.connector.Error as e:
    print(f"  ✗ Database connection failed: {e}")
    print(f"\nTroubleshooting:")
    print(f"  → Check database 'libary' exists in MySQL")
    print(f"  → Verify credentials in .env file")
    print(f"  → Make sure MySQL is running")
    print(f"  → Check user '{db_user}' has access to database 'libary'")
    sys.exit(1)
except Exception as e:
    print(f"  ✗ Unexpected error: {e}")
    sys.exit(1)

# Test 4: Project structure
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

# Check for .env file
if os.path.exists('.env'):
    print(f"  ✓ Configuration file exists: .env")
else:
    print(f"  ✗ Missing file: .env")
    print(f"  → Create .env file in project root")

# Test 5: KNN Configuration
print("\n[TEST 5] Checking KNN configuration...")
knn_k = os.getenv('KNN_K_VALUE')
rec_count = os.getenv('RECOMMENDATIONS_COUNT')

if knn_k and rec_count:
    print(f"  ✓ KNN K Value: {knn_k}")
    print(f"  ✓ Recommendations Count: {rec_count}")
else:
    print(f"  ⚠ KNN configuration not found in .env file")
    print(f"  → Add KNN_K_VALUE and RECOMMENDATIONS_COUNT to .env")

# Final summary
print("\n" + "="*60)
if not missing_folders and len(tables) >= 6:
    print("✅ SUCCESS! Your development environment is ready!")
    print("="*60)
    print("\nConfiguration Summary:")
    print(f"  • Database: {db_name}")
    print(f"  • User: {db_user}")
    print(f"  • Tables: {len(tables)}")
    print(f"  • Python packages: Installed")
    print(f"  • Project structure: Complete")
    print("\nNext steps:")
    print("  1. Start building your Flask application")
    print("  2. Create database models")
    print("  3. Implement KNN recommender")
    print("\nYou're all set to start coding! 🚀")
else:
    print("⚠️  Setup incomplete - please fix issues above")
    if missing_folders:
        print(f"\nMissing folders: {', '.join(missing_folders)}")
    if len(tables) < 6:
        print(f"\nDatabase issue: Only {len(tables)} tables found (expected 6)")
        print("Load the schema.sql file into 'libary' database")
print("="*60)