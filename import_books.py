# import_books_robust.py
import sys
import pandas as pd
from datetime import datetime
from app import create_app, db
from app.models.book import Book


def import_books_from_csv(csv_file):
    print("=" * 60)
    print("IMPORTING BOOKS (Goodreads Dataset Mode)")
    print("=" * 60)

    app = create_app()

    with app.app_context():
        try:
            print(f"Reading: {csv_file}")

            df = pd.read_csv(
                csv_file,
                engine="python",
                on_bad_lines="skip",
                encoding="utf-8"
            )

            print(f"Loaded {len(df)} valid rows")
            print(f"Columns: {list(df.columns)}")

            # Preload existing titles
            existing_titles = {
                t[0].lower()
                for t in db.session.query(Book.title).all()
                if t[0]
            }

            imported = 0
            skipped = 0

            for idx, row in df.iterrows():
                try:
                    # --- TITLE ---
                    title = row.get("title")
                    if pd.isna(title):
                        skipped += 1
                        continue

                    title = str(title).strip()
                    if not title or title.lower() in existing_titles:
                        skipped += 1
                        continue

                    # --- AUTHOR (authors → author) ---
                    author = row.get("authors")
                    if pd.isna(author):
                        author = "Unknown"
                    author = str(author).strip()

                    # --- ISBN ---
                    isbn = row.get("isbn")
                    if pd.isna(isbn):
                        isbn = None
                    else:
                        isbn = str(isbn).strip()[:20]

                    # --- PUBLICATION YEAR (from publication_date) ---
                    year = None
                    pub_date = row.get("publication_date")

                    if pd.notna(pub_date):
                        try:
                            # Goodreads format is usually mm/dd/yyyy
                            dt = datetime.strptime(str(pub_date), "%m/%d/%Y")
                            year = dt.year
                        except:
                            # Fallback: try extracting last 4 digits
                            try:
                                year = int(str(pub_date)[-4:])
                            except:
                                year = None

                    # --- CREATE BOOK ---
                    book = Book(
                        title=title[:255],
                        author=author[:255],
                        isbn=isbn,
                        publication_year=year,
                        total_copies=1,
                        available_copies=1
                    )

                    db.session.add(book)
                    existing_titles.add(title.lower())
                    imported += 1

                    # Batch commit every 100 inserts
                    if imported % 100 == 0:
                        db.session.commit()
                        print(f"  Imported {imported} books...")

                except Exception as row_error:
                    print(f"  Error on row {idx}: {str(row_error)[:80]}")
                    skipped += 1
                    continue

            db.session.commit()

            print("\n" + "=" * 60)
            print(f"✅ Imported: {imported}")
            print(f"⏭ Skipped: {skipped}")
            print(f"📚 Total in DB: {Book.query.count()}")
            print("=" * 60)

            # Show sample
            for book in Book.query.limit(3).all():
                print(f"  • {book.title} by {book.author}")

        except Exception as e:
            db.session.rollback()
            print(f"\n❌ Fatal Error: {e}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python import_books_robust.py data\\books.csv")
        sys.exit(1)

    import_books_from_csv(sys.argv[1])