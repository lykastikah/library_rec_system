# train_recommender.py
# Train KNN model and generate recommendations

from app import create_app
from app.services.knn_recommender import KNNRecommender

app = create_app()

with app.app_context():
    print("="*60)
    print("TRAINING KNN RECOMMENDER SYSTEM")
    print("="*60)
    
    # Create recommender instance
    recommender = KNNRecommender(k=5)
    
    # Step 1: Train the model
    print("\n[STEP 1] Training KNN model...")
    success = recommender.fit()
    
    if not success:
        print("\n❌ Training failed!")
        exit(1)
    
    print("\n✅ Model trained successfully!")
    
    # Step 2: Generate recommendations for all users
    print("\n[STEP 2] Generating recommendations for all users...")
    recommender.generate_for_all_users(n_recommendations=10)
    
    print("\n" + "="*60)
    print("✅ KNN RECOMMENDER SYSTEM READY!")
    print("="*60)
    print("\nNext: View recommendations on user dashboards!")