import os
from dotenv import load_dotenv

load_dotenv()

print("Testing database connection...")

db_name = os.getenv('DB_NAME')
db_user = os.getenv('DB_USER')
db_pass = os.getenv('DB_PASSWORD')
db_host = os.getenv('DB_HOST')

print("DB_NAME:", db_name)
print("DB_USER:", db_user)
print("DB_HOST:", db_host)

try:
    import mysql.connector
    print("mysql.connector: OK")
except:
    print("ERROR: Run pip install mysql-connector-python")
    exit()

try:
    conn = mysql.connector.connect(
        host=db_host,
        user=db_user,
        password=db_pass
    )
    print("MySQL connection: OK")
    
    cursor = conn.cursor()
    cursor.execute("SHOW DATABASES")
    dbs = [d[0] for d in cursor.fetchall()]
    
    if db_name in dbs:
        print("Database exists: YES")
    else:
        print("Database exists: NO - CREATE IT!")
    
    cursor.close()
    conn.close()
    
except Exception as e:
    print("ERROR:", e)