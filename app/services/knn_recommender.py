# app/services/knn_recommender.py
# K-Nearest Neighbors Collaborative Filtering Recommender

import numpy as np
from sklearn.neighbors import NearestNeighbors
from scipy.sparse import csr_matrix
from app import db
from app.models.user import User
from app.models.book import Book
from app.models.borrowing import Borrowing
from app.models.recommendation import Recommendation
from datetime import datetime

class KNNRecommender:
    """
    K-Nearest Neighbors Collaborative Filtering Recommender System

    Finds similar users based on borrowing patterns and recommends
    books those similar users have borrowed.
    """

    def __init__(self, k=5):
        self.k = k
        self.model = None
        self.user_item_matrix = None
        self.user_mapper = {}
        self.user_inv_mapper = {}
        self.book_mapper = {}
        self.book_inv_mapper = {}

    # ── Matrix construction ───────────────────────────────────────────────────

    def create_user_item_matrix(self):
        """Create a user-item interaction matrix from borrowing data."""
        print("Creating user-item matrix...")

        borrowings = Borrowing.query.all()
        if not borrowings:
            print("No borrowing data found!")
            return None, {}, {}

        user_ids = list(set(b.user_id for b in borrowings))
        book_ids = list(set(b.book_id for b in borrowings))

        self.user_mapper     = {uid: idx for idx, uid in enumerate(user_ids)}
        self.user_inv_mapper = {idx: uid for uid, idx in self.user_mapper.items()}
        self.book_mapper     = {bid: idx for idx, bid in enumerate(book_ids)}
        self.book_inv_mapper = {idx: bid for bid, idx in self.book_mapper.items()}

        n_users = len(user_ids)
        n_books = len(book_ids)
        print(f"Matrix shape: {n_users} users x {n_books} books")

        matrix = np.zeros((n_users, n_books))
        for b in borrowings:
            matrix[self.user_mapper[b.user_id], self.book_mapper[b.book_id]] += 1

        self.user_item_matrix = csr_matrix(matrix)
        print(f"Created sparse matrix with {self.user_item_matrix.nnz} non-zero entries")
        return self.user_item_matrix, self.user_mapper, self.book_mapper

    # ── Training ──────────────────────────────────────────────────────────────

    def fit(self):
        """Train the KNN model on the user-item matrix."""
        print(f"\nTraining KNN model with k={self.k}...")

        if self.user_item_matrix is None:
            self.create_user_item_matrix()

        if self.user_item_matrix is None or self.user_item_matrix.shape[0] == 0:
            print("Cannot train: no data available")
            return False

        self.model = NearestNeighbors(
            n_neighbors=min(self.k + 1, self.user_item_matrix.shape[0]),
            metric='cosine',
            algorithm='brute'
        )
        self.model.fit(self.user_item_matrix)
        print("✓ KNN model trained successfully!")
        return True

    # ── Core recommendation logic ─────────────────────────────────────────────

    def get_recommendations(self, user_id, n_recommendations=10):
        """Get book recommendations for a user."""
        print(f"\nGenerating recommendations for user {user_id}...")

        if user_id not in self.user_mapper:
            print(f"User {user_id} not in training data, using cold start...")
            return self.cold_start_recommendations(user_id, n_recommendations)

        user_idx    = self.user_mapper[user_id]
        user_vector = self.user_item_matrix[user_idx]

        distances, indices = self.model.kneighbors(
            user_vector,
            n_neighbors=min(self.k + 1, self.user_item_matrix.shape[0])
        )

        neighbor_indices   = indices.flatten()[1:]
        neighbor_distances = distances.flatten()[1:]
        print(f"Found {len(neighbor_indices)} similar users")

        recommendations = {}
        for idx, distance in zip(neighbor_indices, neighbor_distances):
            neighbor_books = self.user_item_matrix[idx].toarray().flatten()
            similarity = 1 - distance
            for book_idx, count in enumerate(neighbor_books):
                if count > 0:
                    book_id = self.book_inv_mapper[book_idx]
                    if not self.user_has_borrowed(user_id, book_id):
                        recommendations[book_id] = recommendations.get(book_id, 0) + similarity * count

        sorted_recs = sorted(recommendations.items(), key=lambda x: x[1], reverse=True)[:n_recommendations]
        print(f"Generated {len(sorted_recs)} recommendations")
        return sorted_recs

    def user_has_borrowed(self, user_id, book_id):
        """Check if a user has already borrowed a book."""
        return Borrowing.query.filter_by(user_id=user_id, book_id=book_id).first() is not None

    def cold_start_recommendations(self, user_id, n_recommendations=10):
        """Fallback: return popular books for users with no history."""
        print("Using cold start: returning popular books...")
        popular = db.session.query(
            Borrowing.book_id,
            db.func.count(Borrowing.borrowing_id).label('count')
        ).group_by(Borrowing.book_id).order_by(db.desc('count')).limit(n_recommendations).all()

        recommendations = [(bid, float(cnt)) for bid, cnt in popular]
        print(f"Returning {len(recommendations)} popular books")
        return recommendations

    # ── Persistence ───────────────────────────────────────────────────────────

    def save_recommendations(self, user_id, recommendations):
        """Save a recommendation list to the database."""
        print(f"\nSaving {len(recommendations)} recommendations for user {user_id}...")
        Recommendation.query.filter_by(user_id=user_id).delete()
        for book_id, score in recommendations:
            db.session.add(Recommendation(
                user_id=user_id,
                book_id=book_id,
                score=float(score),
                generation_timestamp=datetime.utcnow()
            ))
        db.session.commit()
        print("✓ Recommendations saved to database")

    # ── Per-user generation ───────────────────────────────────────────────────

    def generate_for_user(self, user_id, n_recommendations=10, save=True):
        """
        Generate and optionally save recommendations for a single user.
        Automatically falls back to cold-start for new users.
        """
        user_borrows = Borrowing.query.filter_by(user_id=user_id).count()

        if user_borrows == 0:
            return self._generate_cold_start_recommendations(user_id, n_recommendations, save)

        # Regular KNN path
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")

        user_idx = self.user_mapper.get(user_id)
        if user_idx is None:
            return self._generate_cold_start_recommendations(user_id, n_recommendations, save)

        user_vector = self.user_item_matrix[user_idx]
        distances, indices = self.model.kneighbors(
            user_vector,
            n_neighbors=min(self.k + 1, self.user_item_matrix.shape[0])
        )

        neighbor_indices   = indices.flatten()[1:]
        neighbor_distances = distances.flatten()[1:]

        user_books = {
            b.book_id for b in Borrowing.query.filter_by(user_id=user_id).all()
        }

        recommendations = {}
        for idx, distance in zip(neighbor_indices, neighbor_distances):
            similarity      = 1 - distance
            neighbor_books  = self.user_item_matrix[idx].toarray().flatten()
            for book_idx, count in enumerate(neighbor_books):
                if count > 0:
                    book_id = self.book_inv_mapper[book_idx]
                    if book_id not in user_books:
                        recommendations[book_id] = recommendations.get(book_id, 0) + similarity * count

        top_recs = sorted(recommendations.items(), key=lambda x: x[1], reverse=True)[:n_recommendations]

        if save:
            Recommendation.query.filter_by(user_id=user_id).delete()
            for book_id, score in top_recs:
                db.session.add(Recommendation(
                    user_id=user_id,
                    book_id=book_id,
                    score=float(score),
                    generation_timestamp=datetime.utcnow()
                ))
            db.session.commit()

        return top_recs

    def _generate_cold_start_recommendations(self, user_id, n_recommendations=10, save=True):
        """
        Recommendations for users with no borrowing history.
        Blends popular, recent, highly-rated, and genre-diverse books.
        """
        from app.models.rating import Rating
        from datetime import timedelta

        print(f"Generating cold start recommendations for user {user_id}...")
        recommendations = []
        seen_ids = set()

        def add(book_id, score):
            if book_id not in seen_ids:
                recommendations.append((book_id, score))
                seen_ids.add(book_id)

        thirty_days_ago = datetime.utcnow() - timedelta(days=30)

        # 1. Popular in last 30 days
        popular = db.session.query(
            Book.book_id,
            db.func.count(Borrowing.borrowing_id).label('cnt')
        ).join(Borrowing).filter(
            Book.available_copies > 0,
            Borrowing.borrow_date >= thirty_days_ago.date()
        ).group_by(Book.book_id).order_by(db.desc('cnt')).limit(n_recommendations // 2).all()

        for bid, cnt in popular:
            add(bid, float(cnt))

        # 2. Recently added
        if len(recommendations) < n_recommendations:
            for book in Book.query.filter(Book.available_copies > 0).order_by(Book.book_id.desc()).limit(n_recommendations // 4).all():
                add(book.book_id, 5.0)

        # 3. Highly rated (min 3 ratings)
        if len(recommendations) < n_recommendations:
            top_rated = db.session.query(
                Book.book_id,
                db.func.avg(Rating.rating).label('avg')
            ).join(Rating).filter(Book.available_copies > 0).group_by(Book.book_id).having(
                db.func.count(Rating.rating_id) >= 3
            ).order_by(db.desc('avg')).limit(n_recommendations // 4).all()

            for bid, avg in top_rated:
                add(bid, float(avg))

        # 4. Genre diversity
        if len(recommendations) < n_recommendations:
            genres = db.session.query(Book.genre).distinct().filter(Book.genre.isnot(None)).limit(5).all()
            for (genre,) in genres:
                book = Book.query.filter_by(genre=genre).filter(Book.available_copies > 0).first()
                if book:
                    add(book.book_id, 3.0)
                if len(recommendations) >= n_recommendations:
                    break

        # 5. Absolute fallback
        if not recommendations:
            for book in Book.query.filter(Book.available_copies > 0).limit(n_recommendations).all():
                add(book.book_id, 2.0)

        recommendations = recommendations[:n_recommendations]

        if save:
            Recommendation.query.filter_by(user_id=user_id).delete()
            for book_id, score in recommendations:
                db.session.add(Recommendation(
                    user_id=user_id,
                    book_id=book_id,
                    score=float(score),
                    generation_timestamp=datetime.utcnow()
                ))
            db.session.commit()
            print(f"Saved {len(recommendations)} cold start recommendations for user {user_id}")

        return recommendations

    # ── Batch generation ──────────────────────────────────────────────────────

    def generate_for_all_users(self, n_recommendations=10):
        """Generate recommendations for every user in the database."""
        print("\n" + "=" * 60)
        print("GENERATING RECOMMENDATIONS FOR ALL USERS")
        print("=" * 60)

        users = User.query.all()
        print(f"\nFound {len(users)} users")

        for user in users:
            print(f"\nUser: {user.username}")
            try:
                self.generate_for_user(user.user_id, n_recommendations, save=True)
                print("✓ Generated recommendations")
            except Exception as e:
                print(f"❌ Error: {e}")

        print("\n" + "=" * 60)
        print("✅ BATCH RECOMMENDATION GENERATION COMPLETE")
        print("=" * 60)