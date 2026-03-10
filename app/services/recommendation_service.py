# app/services/recommendation_service.py

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors
from app.models.book import Book
from app import db


class KNNRecommender:

    def __init__(self):
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.model = NearestNeighbors(metric="cosine", algorithm="brute")
        self.book_data = None
        self.tfidf_matrix = None

    def load_data(self):
        books = Book.query.all()

        data = []
        for book in books:
            combined_text = f"{book.title} {book.author} {book.genre or ''}"
            data.append({
                "book_id": book.book_id,
                "title": book.title,
                "text": combined_text
            })

        self.book_data = pd.DataFrame(data)

        self.tfidf_matrix = self.vectorizer.fit_transform(self.book_data["text"])
        self.model.fit(self.tfidf_matrix)

    def recommend(self, book_title, k=5):
        if self.book_data is None:
            self.load_data()

        matches = self.book_data[
            self.book_data["title"].str.lower() == book_title.lower()
        ]

        if matches.empty:
            return []

        idx = matches.index[0]

        distances, indices = self.model.kneighbors(
            self.tfidf_matrix[idx],
            n_neighbors=k + 1
        )

        recommendations = []

        for i in indices[0][1:]:  # skip itself
            recommendations.append(self.book_data.iloc[i]["title"])

        return recommendations