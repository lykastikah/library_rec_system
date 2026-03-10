# create_book_lists_tables.py
from app import create_app, db
from sqlalchemy import text

app = create_app()

with app.app_context():
    print("Creating book lists tables...")

    try:
        # Create book_lists table
        db.session.execute(text("""
            CREATE TABLE IF NOT EXISTS book_lists (
                list_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                name VARCHAR(100) NOT NULL,
                description TEXT,
                is_public BOOLEAN DEFAULT FALSE,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_book_lists_user
                    FOREIGN KEY (user_id)
                    REFERENCES users(user_id)
                    ON DELETE CASCADE,
                INDEX idx_user_id (user_id),
                INDEX idx_public (is_public)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """))

        # Create book_list_items table
        db.session.execute(text("""
            CREATE TABLE IF NOT EXISTS book_list_items (
                item_id INT AUTO_INCREMENT PRIMARY KEY,
                list_id INT NOT NULL,
                book_id INT NOT NULL,
                added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                note TEXT,
                CONSTRAINT fk_items_list
                    FOREIGN KEY (list_id)
                    REFERENCES book_lists(list_id)
                    ON DELETE CASCADE,
                CONSTRAINT fk_items_book
                    FOREIGN KEY (book_id)
                    REFERENCES books(book_id)
                    ON DELETE CASCADE,
                UNIQUE KEY unique_list_book (list_id, book_id),
                INDEX idx_list_id (list_id),
                INDEX idx_book_id (book_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """))

        db.session.commit()
        print("✅ Book lists tables created successfully!")

    except Exception as e:
        db.session.rollback()
        print(f"❌ Error: {e}")