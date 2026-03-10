# run.py
from app import create_app

app = create_app()

if __name__ == '__main__':
    print("="*60)
    print("🚀 LIBRARY RECOMMENDATION SYSTEM")
    print("="*60)
    print("Running on: http://127.0.0.1:5000/")
    print("Press CTRL+C to stop")
    print("="*60)
    
    app.run(host='127.0.0.1', port=5000, debug=True)