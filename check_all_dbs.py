import os
from dotenv import load_dotenv
import mysql.connector

load_dotenv()

db_user = os.getenv('DB_USER')
db_pass = os.getenv('DB_PASSWORD')
db_host = os.getenv('DB_HOST')

conn = mysql.connector.connect(
    host=db_host,
    user=db_user,
    password=db_pass
)

cursor = conn.cursor()
cursor.execute("SHOW DATABASES")
databases = [d[0] for d in cursor.fetchall()]

print("Checking all databases for tables:\n")

for db in databases:
    if db not in ['information_schema', 'mysql', 'performance_schema', 'sys']:
        try:
            cursor.execute(f"USE {db}")
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            
            if tables:
                print(f"{db}: {len(tables)} tables")
                for t in tables:
                    print(f"  - {t[0]}")
            else:
                print(f"{db}: 0 tables (empty)")
                
        except:
            print(f"{db}: (cannot access)")
    
cursor.close()
conn.close()