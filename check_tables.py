import os
from dotenv import load_dotenv
import mysql.connector

load_dotenv()

db_name = os.getenv('DB_NAME')
db_user = os.getenv('DB_USER')
db_pass = os.getenv('DB_PASSWORD')
db_host = os.getenv('DB_HOST')

print("Checking tables in database:", db_name)

try:
    conn = mysql.connector.connect(
        host=db_host,
        user=db_user,
        password=db_pass,
        database=db_name
    )
    
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES")
    tables = [t[0] for t in cursor.fetchall()]
    
    print("\nTables found:", len(tables))
    for table in tables:
        print("  -", table)
    
    expected = ['users', 'books', 'borrowing', 'recommendations', 'feedback', 'system_config']
    missing = [t for t in expected if t not in tables]
    
    if missing:
        print("\nMISSING TABLES:", missing)
        print("You need to load schema.sql in MySQL Workbench")
    else:
        print("\nSUCCESS! All 6 tables exist!")
    
    cursor.close()
    conn.close()
    
except Exception as e:
    print("ERROR connecting to database:", e)
    print("\nUser may not have permission.")
    print("Run in MySQL Workbench:")
    print("  GRANT ALL ON libary.* TO 'library_user'@'localhost';")
    print("  FLUSH PRIVILEGES;")