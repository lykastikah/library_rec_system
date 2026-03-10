import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

print("Attempting connection...")

try:
    conn = mysql.connector.connect(
        host='localhost',
        user='library_user',
        password='LibraryPass2024!',
        database='libary',
        connection_timeout=5
    )
    print("SUCCESS! Connected to database")
    
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    result = cursor.fetchone()
    print(f"Query worked! Users table exists")
    
    cursor.close()
    conn.close()
    
except mysql.connector.Error as err:
    print(f"ERROR: {err}")
    print("\nThis means:")
    if "Access denied" in str(err):
        print("  - Wrong password or user doesn't exist")
        print("  - Run GRANT command in MySQL Workbench")
    elif "Unknown database" in str(err):
        print("  - Database 'libary' doesn't exist")
    elif "Cannot connect" in str(err):
        print("  - MySQL server is not running")
    else:
        print("  - Check your .env file settings")
        
except Exception as e:
    print(f"UNEXPECTED ERROR: {e}")