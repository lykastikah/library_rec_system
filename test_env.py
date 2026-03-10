from dotenv import load_dotenv
import os

load_dotenv()

print("Testing .env file...")
print(f"DB_NAME: {os.getenv('DB_NAME')}")
print(f"DB_USER: {os.getenv('DB_USER')}")
print(f"DB_HOST: {os.getenv('DB_HOST')}")

if os.getenv('DB_NAME') == 'libary':
    print("\n✅ .env file is configured correctly for 'libary' database!")
else:
    print(f"\n❌ Wrong database name: {os.getenv('DB_NAME')}")
    print("Expected: libary")