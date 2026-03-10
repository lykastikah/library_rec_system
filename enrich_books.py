# enrich_books.py
# Script to enrich book data from Open Library API

from app import create_app, db
from app.models.book import Book
from app.services.openlibrary_service import OpenLibraryService

app = create_app()


def clean_isbn(isbn):
    """Normalize ISBN for API queries"""
    return isbn.replace("-", "").replace(" ", "").strip()


with app.app_context():
    print("=" * 70)
    print("ENRICHING BOOKS WITH OPEN LIBRARY DATA")
    print("=" * 70)

    books = Book.query.filter(Book.isbn.isnot(None)).all()
    total = len(books)

    print(f"\nFound {total} books with ISBNs")

    if total == 0:
        print("No books to enrich. Exiting.")
        exit()

    enriched_count = 0
    updated_count = 0
    skipped_count = 0

    print("\nStarting enrichment process...\n")

    for index, book in enumerate(books, start=1):
        print(f"[{index}/{total}] Processing: {book.title}")

        # Clean ISBN before passing to service
        book.isbn = clean_isbn(book.isbn)

        enriched = OpenLibraryService.enrich_book_data(book)

        if not enriched or not enriched.get("openlibrary_data"):
            print("  ⚠ No Open Library data found")
            skipped_count += 1
            continue

        enriched_count += 1
        updated = False

        # Cover image
        if enriched.get("cover_url") and not book.cover_image_url:
            book.cover_image_url = enriched["cover_url"]
            print("  ✓ Cover image added")
            updated = True

        # Description
        if enriched.get("description") and not book.description:
            book.description = enriched["description"]
            print("  ✓ Description added")
            updated = True

        # Subjects & Genre
        subjects = enriched.get("subjects")
        if subjects:
            # Store full subjects list
            book.subject_classification = ", ".join(subjects)

            # Set a primary genre if missing
            if not book.genre:
                book.genre = subjects[0]
                print(f"  ✓ Genre set: {book.genre}")
                updated = True

        if updated:
            updated_count += 1

        # Commit every 10 books to reduce DB overhead
        if index % 10 == 0:
            db.session.commit()
            print("Batch committed")

    # Final commit
    db.session.commit()

    print("\n" + "=" * 70)
    print("ENRICHMENT COMPLETE")
    print("=" * 70)
    print(f"Books processed : {total}")
    print(f"Data found      : {enriched_count}")
    print(f"Books updated   : {updated_count}")
    print(f"Books skipped   : {skipped_count}")
    print("=" * 70)