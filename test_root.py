import mysql.connector

print("Testing with root user...")

try:
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='otienogloria@2010',  
        database='libary',
        connection_timeout=5
    )
    print("SUCCESS with root!")
    
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES")
    tables = cursor.fetchall()
    print(f"Found {len(tables)} tables")
    
    cursor.close()
    conn.close()
    
except Exception as e:
    print(f"ERROR: {e}")