# app/services/openlibrary_service.py

import requests
from time import sleep


class OpenLibraryService:
    BASE_URL = "https://openlibrary.org"
    COVERS_URL = "https://covers.openlibrary.org/b"

    @staticmethod
    def clean_isbn(isbn):
        return isbn.replace("-", "").replace(" ", "").strip()

    @staticmethod
    def search_by_isbn(isbn):
        try:
            isbn = OpenLibraryService.clean_isbn(isbn)
            url = f"{OpenLibraryService.BASE_URL}/isbn/{isbn}.json"
            r = requests.get(url, timeout=5)
            return r.json() if r.status_code == 200 else None
        except Exception as e:
            print(f"[ISBN ERROR] {isbn}: {e}")
            return None

    @staticmethod
    def search_by_title(title, author=None):
        try:
            params = {"title": title}
            if author:
                params["author"] = author

            url = f"{OpenLibraryService.BASE_URL}/search.json"
            r = requests.get(url, params=params, timeout=5)

            if r.status_code == 200:
                return r.json().get("docs", [])[:5]
            return []
        except Exception as e:
            print(f"[TITLE ERROR] {title}: {e}")
            return []

    @staticmethod
    def cover_exists(url):
        try:
            r = requests.head(url, timeout=3)
            return r.status_code == 200
        except:
            return False

    @staticmethod
    def get_work_details(work_key):
        try:
            url = f"{OpenLibraryService.BASE_URL}{work_key}.json"
            r = requests.get(url, timeout=5)
            return r.json() if r.status_code == 200 else None
        except Exception as e:
            print(f"[WORK ERROR] {work_key}: {e}")
            return None

    @staticmethod
    def enrich_book_data(book):
        enriched = {
            "openlibrary_data": None,
            "cover_url": None,
            "description": None,
            "subjects": []
        }

        isbn = OpenLibraryService.clean_isbn(book.isbn) if book.isbn else None

        # 1️⃣ TRY ISBN FIRST
        ol_data = OpenLibraryService.search_by_isbn(isbn) if isbn else None

        # 2️⃣ FALLBACK TO TITLE SEARCH
        if not ol_data and book.title:
            print("  ↪ Falling back to title search")
            results = OpenLibraryService.search_by_title(book.title, book.author)
            if results:
                ol_data = results[0]

        if not ol_data:
            return enriched  # nothing found

        enriched["openlibrary_data"] = ol_data

        # 3️⃣ COVER
        if isbn:
            cover = f"{OpenLibraryService.COVERS_URL}/isbn/{isbn}-L.jpg"
            if OpenLibraryService.cover_exists(cover):
                enriched["cover_url"] = cover

        # 4️⃣ DESCRIPTION & SUBJECTS
        work_key = None
        if isinstance(ol_data, dict) and "works" in ol_data:
            work_key = ol_data["works"][0]["key"]
        elif "key" in ol_data and ol_data["key"].startswith("/works/"):
            work_key = ol_data["key"]

        if work_key:
            work = OpenLibraryService.get_work_details(work_key)
            if work:
                desc = work.get("description")
                if isinstance(desc, dict):
                    enriched["description"] = desc.get("value")
                elif isinstance(desc, str):
                    enriched["description"] = desc

                enriched["subjects"] = work.get("subjects", [])[:10]

        return enriched

    @staticmethod
    def batch_enrich_books(books, delay=0.5):
        results = []
        for book in books:
            results.append(OpenLibraryService.enrich_book_data(book))
            sleep(delay)
        return results