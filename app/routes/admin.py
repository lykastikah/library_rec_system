# app/routes/admin.py
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from functools import wraps
from app import db
from app.models.user import User
from app.models.book import Book
from app.models.borrowing import Borrowing
from app.models.recommendation import Recommendation
from datetime import datetime, timedelta, date

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    """Decorator to require admin access"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'danger')
            return redirect(url_for('auth.login'))
        if not current_user.is_admin():
            flash('Admin access required.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/')
@login_required
@admin_required
def dashboard():
    """Admin dashboard with system statistics"""
    
    total_users = User.query.count()
    total_books = Book.query.count()
    total_borrowings = Borrowing.query.count()
    active_borrowings = Borrowing.query.filter_by(status='borrowed').count()
    
    recent_borrowings = Borrowing.query.order_by(
        Borrowing.borrow_date.desc()
    ).limit(10).all()
    
    recent_users = User.query.order_by(
        User.registration_date.desc()
    ).limit(5).all()
    
    popular_books = db.session.query(
        Book,
        db.func.count(Borrowing.borrowing_id).label('borrow_count')
    ).join(Borrowing).group_by(Book.book_id).order_by(
        db.desc('borrow_count')
    ).limit(10).all()
    
    genre_stats = db.session.query(
        Book.genre,
        db.func.count(Book.book_id).label('count')
    ).filter(Book.genre.isnot(None)).group_by(Book.genre).order_by(
        db.desc('count')
    ).limit(10).all()
    
    stats = {
        'total_users':      total_users,
        'total_books':      total_books,
        'total_borrowings': total_borrowings,
        'active_borrowings':active_borrowings,
        'available_books':  Book.query.filter(Book.available_copies > 0).count()
    }
    
    return render_template('admin/dashboard.html',
                           stats=stats,
                           recent_borrowings=recent_borrowings,
                           recent_users=recent_users,
                           popular_books=popular_books,
                           genre_stats=genre_stats)


@admin_bp.route('/users')
@login_required
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    users = User.query.order_by(User.registration_date.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    return render_template('admin/users.html', users=users)


@admin_bp.route('/users/<int:user_id>')
@login_required
@admin_required
def user_detail(user_id):
    user = User.query.get_or_404(user_id)
    borrowings = Borrowing.query.filter_by(user_id=user_id).order_by(
        Borrowing.borrow_date.desc()
    ).all()
    recommendations = Recommendation.query.filter_by(user_id=user_id).limit(10).all()
    stats = {
        'total_borrowings':  len(borrowings),
        'active_borrowings': len([b for b in borrowings if b.status == 'borrowed']),
        'recommendations_count': len(recommendations)
    }
    return render_template('admin/user_detail.html',
                           user=user,
                           borrowings=borrowings,
                           recommendations=recommendations,
                           stats=stats)



@admin_bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    user = User.query.get_or_404(user_id)

    if request.method == 'POST':
        full_name      = request.form.get('full_name', '').strip()
        email          = request.form.get('email', '').strip().lower()
        user_type      = request.form.get('user_type', 'patron')
        account_status = request.form.get('account_status', 'active')
        new_password   = request.form.get('new_password', '').strip()

        # Check email uniqueness (exclude current user)
        existing = User.query.filter_by(email=email).first()
        if existing and existing.user_id != user_id:
            flash('That email is already used by another account.', 'danger')
            return redirect(url_for('admin.edit_user', user_id=user_id))

        user.full_name      = full_name
        user.email          = email
        user.user_type      = user_type
        user.account_status = account_status

        if new_password:
            if len(new_password) < 6:
                flash('Password must be at least 6 characters.', 'danger')
                return redirect(url_for('admin.edit_user', user_id=user_id))
            user.set_password(new_password)

        db.session.commit()
        flash(f'User "{user.username}" updated successfully.', 'success')
        return redirect(url_for('admin.user_detail', user_id=user_id))

    return render_template('admin/edit_user.html', user=user)


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)

    # Prevent deleting yourself
    if user.user_id == current_user.user_id:
        flash('You cannot delete your own account.', 'danger')
        return redirect(url_for('admin.users'))

    try:
        # Delete related records first
        from app.models.recommendation import Recommendation
        Borrowing.query.filter_by(user_id=user_id).delete()
        Recommendation.query.filter_by(user_id=user_id).delete()
        db.session.delete(user)
        db.session.commit()
        flash(f'User "{user.username}" has been deleted.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting user: {str(e)}', 'danger')

    return redirect(url_for('admin.users'))


@admin_bp.route('/books')
@login_required
@admin_required
def books():
    page   = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    query  = Book.query
    if search:
        query = query.filter(
            db.or_(
                Book.title.ilike(f'%{search}%'),
                Book.author.ilike(f'%{search}%')
            )
        )
    books = query.order_by(Book.title).paginate(page=page, per_page=20, error_out=False)
    return render_template('admin/books.html', books=books, search=search)


@admin_bp.route('/books/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_book():
    if request.method == 'POST':
        title            = request.form.get('title')
        author           = request.form.get('author')
        isbn             = request.form.get('isbn')
        publication_year = request.form.get('publication_year')
        publisher        = request.form.get('publisher')
        genre            = request.form.get('genre')
        description      = request.form.get('description')
        cover_url        = request.form.get('cover_image_url')
        total_copies     = request.form.get('total_copies', 1, type=int)

        book = Book(
            title            = title,
            author           = author,
            isbn             = isbn or None,
            publication_year = int(publication_year) if publication_year else None,
            publisher        = publisher or None,
            genre            = genre or None,
            description      = description or None,
            total_copies     = total_copies,
            available_copies = total_copies,
            cover_image_url  = cover_url or None,
        )
        db.session.add(book)
        db.session.commit()
        flash(f'Book "{title}" added successfully!', 'success')
        return redirect(url_for('admin.books'))

    return render_template('admin/add_book.html')


@admin_bp.route('/books/<int:book_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_book(book_id):
    book = Book.query.get_or_404(book_id)
    if request.method == 'POST':
        book.title            = request.form.get('title')
        book.author           = request.form.get('author')
        book.isbn             = request.form.get('isbn')
        book.publication_year = int(request.form.get('publication_year')) if request.form.get('publication_year') else None
        book.publisher        = request.form.get('publisher')
        book.genre            = request.form.get('genre')
        book.description      = request.form.get('description')
        book.total_copies     = int(request.form.get('total_copies', 1))
        cover_url             = request.form.get('cover_image_url')
        if cover_url:
            book.cover_image_url = cover_url
        db.session.commit()
        flash(f'Book "{book.title}" updated successfully!', 'success')
        return redirect(url_for('admin.books'))
    return render_template('admin/edit_book.html', book=book)


@admin_bp.route('/books/<int:book_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_book(book_id):
    book = Book.query.get_or_404(book_id)
    if Borrowing.query.filter_by(book_id=book_id, status='borrowed').first():
        flash('Cannot delete book with active borrowings!', 'danger')
        return redirect(url_for('admin.books'))
    title = book.title
    db.session.delete(book)
    db.session.commit()
    flash(f'Book "{title}" deleted successfully!', 'success')
    return redirect(url_for('admin.books'))


@admin_bp.route('/borrowings')
@login_required
@admin_required
def borrowings():
    page   = request.args.get('page', 1, type=int)
    status = request.args.get('status', '').strip()
    query  = Borrowing.query
    if status:
        query = query.filter_by(status=status)
    borrowings = query.order_by(Borrowing.borrow_date.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    return render_template('admin/borrowings.html',
                           borrowings=borrowings,
                           current_status=status,
                           today=date.today())


@admin_bp.route('/analytics')
@login_required
@admin_required
def analytics():
    from app.models.rating import Rating

    thirty_days_ago = datetime.utcnow() - timedelta(days=30)

    total_users       = User.query.count()
    total_books       = Book.query.count()
    total_borrowings  = Borrowing.query.count()
    active_borrowings = Borrowing.query.filter_by(status='borrowed').count()
    available_books   = Book.query.filter(Book.available_copies > 0).count()
    new_users_30d     = User.query.filter(User.registration_date >= thirty_days_ago).count()
    total_ratings     = Rating.query.count()
    avg_rating        = db.session.query(db.func.avg(Rating.rating)).scalar() or 0

    summary = {
        'total_users':       total_users,
        'total_books':       total_books,
        'total_borrowings':  total_borrowings,
        'active_borrowings': active_borrowings,
        'available_books':   available_books,
        'new_users_30d':     new_users_30d,
        'total_ratings':     total_ratings,
        'avg_rating':        avg_rating,
    }

    recent_borrowings = Borrowing.query.filter(
        Borrowing.borrow_date >= thirty_days_ago.date()
    ).all()

    borrowing_by_date = {}
    for b in recent_borrowings:
        date_str = b.borrow_date.strftime('%Y-%m-%d')
        borrowing_by_date[date_str] = borrowing_by_date.get(date_str, 0) + 1

    total_30d   = len(recent_borrowings)
    avg_per_day = total_30d / 30 if total_30d > 0 else 0
    peak_day    = max(borrowing_by_date.values()) if borrowing_by_date else 0

    borrowing_stats = {
        'total_30d':   total_30d,
        'avg_per_day': avg_per_day,
        'peak_day':    peak_day,
    }

    most_borrowed = db.session.query(
        Book,
        db.func.count(Borrowing.borrowing_id).label('count'),
        db.func.avg(Rating.rating).label('avg_rating')
    ).join(Borrowing).outerjoin(Rating).group_by(Book.book_id).order_by(
        db.desc('count')
    ).limit(10).all()

    least_borrowed = db.session.query(
        Book,
        db.func.count(Borrowing.borrowing_id).label('count')
    ).join(Borrowing).group_by(Book.book_id).having(
        db.func.count(Borrowing.borrowing_id) <= 3
    ).order_by(db.asc('count')).limit(10).all()

    borrowed_ids = [bid[0] for bid in db.session.query(Borrowing.book_id.distinct()).all()]
    cold_start_books = Book.query.filter(~Book.book_id.in_(borrowed_ids)).limit(10).all()
    cold_start_count = Book.query.filter(~Book.book_id.in_(borrowed_ids)).count()

    active_users = db.session.query(
        User,
        db.func.count(Borrowing.borrowing_id).label('borrow_count'),
        db.func.count(Rating.rating_id).label('rating_count')
    ).outerjoin(Borrowing).outerjoin(Rating).group_by(User.user_id).order_by(
        db.desc('borrow_count')
    ).limit(10).all()

    genre_stats = db.session.query(
        Book.genre,
        db.func.count(Book.book_id).label('count')
    ).filter(Book.genre.isnot(None)).group_by(Book.genre).order_by(
        db.desc('count')
    ).limit(10).all()

    genre_labels = [g[0] for g in genre_stats]
    genre_counts = [g[1] for g in genre_stats]

    top_rated = db.session.query(
        Book,
        db.func.avg(Rating.rating).label('avg_rating'),
        db.func.count(Rating.rating_id).label('rating_count')
    ).join(Rating).group_by(Book.book_id).having(
        db.func.count(Rating.rating_id) >= 3
    ).order_by(db.desc('avg_rating')).limit(8).all()

    return render_template('admin/analytics.html',
                           summary=summary,
                           borrowing_by_date=borrowing_by_date,
                           borrowing_stats=borrowing_stats,
                           most_borrowed=most_borrowed,
                           least_borrowed=least_borrowed,
                           cold_start_books=cold_start_books,
                           cold_start_count=cold_start_count,
                           active_users=active_users,
                           genre_stats=genre_stats,
                           genre_labels=genre_labels,
                           genre_counts=genre_counts,
                           top_rated=top_rated)


@admin_bp.route('/cold-start-books')
@login_required
@admin_required
def cold_start_books():
    borrowed_ids = [bid[0] for bid in db.session.query(Borrowing.book_id.distinct()).all()]
    books = Book.query.filter(~Book.book_id.in_(borrowed_ids)).all()
    return render_template('admin/cold_start_books.html', books=books)


# ── ISBN fetch — fixed ────────────────────────────────────────────────────────

@admin_bp.route('/api/fetch-isbn')
@login_required
@admin_required
def fetch_isbn():
    """
    Fetch book metadata from Open Library by ISBN.

    Root cause of previous 'Error fetching data' bug:
      The original route called requests.get() for each author key inside
      the main try/except, but the import was `import requests` (shadowing
      the top-level import in some setups) and any timeout/network error on
      an author sub-request would propagate up and crash the entire route
      before it could return a JSON error response — causing the JS fetch()
      to throw instead of receiving a JSON body.

    Fix:
      - Each author sub-request is wrapped in its own try/except so one
        failing author lookup never aborts the whole response.
      - Cover existence is verified with a HEAD request; OL returns a 1×1
        blank GIF (< 500 bytes) for unknown ISBNs which we treat as missing.
      - All imports are at the top of the function to avoid shadowing issues.
      - The outer except now always returns valid JSON instead of letting
        Flask generate an HTML 500 page (which the JS fetch() couldn't parse).
    """
    import re
    import requests as http
    from app.services.openlibrary_service import OpenLibraryService

    isbn = request.args.get('isbn', '').strip()
    if not isbn:
        return jsonify({'success': False, 'message': 'ISBN is required'})

    try:
        ol_data = OpenLibraryService.search_by_isbn(isbn)
        if not ol_data:
            return jsonify({'success': False, 'message': 'Book not found in Open Library'})

        # ── Title ─────────────────────────────────────────────────────────────
        title = ol_data.get('title', '')

        # ── Authors ───────────────────────────────────────────────────────────
        # OL edition JSON has two possible author shapes:
        #   [{"key": "/authors/OL…"}]               (direct)
        #   [{"author": {"key": "/authors/OL…"}}]   (typed link)
        authors = []
        for stub in ol_data.get('authors', []):
            if not isinstance(stub, dict):
                continue
            key = stub.get('key') or (
                stub.get('author', {}).get('key')
                if isinstance(stub.get('author'), dict) else None
            )
            if not key:
                continue
            try:                                          # ← isolated try/except
                r = http.get(
                    f"https://openlibrary.org{key}.json",
                    timeout=4
                )
                if r.status_code == 200:
                    name = r.json().get('name', '').strip()
                    if name:
                        authors.append(name)
            except Exception as ae:
                print(f"[AUTHOR FETCH] {key}: {ae}")     # log but continue

        author = ', '.join(authors)

        # ── Publisher ─────────────────────────────────────────────────────────
        publishers = ol_data.get('publishers', [])
        publisher  = publishers[0] if publishers else ''

        # ── Year ──────────────────────────────────────────────────────────────
        year = None
        publish_date = ol_data.get('publish_date', '')
        if publish_date:
            m = re.search(r'\d{4}', publish_date)
            if m:
                year = int(m.group())

        # ── Cover ─────────────────────────────────────────────────────────────
        clean_isbn = OpenLibraryService.clean_isbn(isbn)
        cover_url  = f"https://covers.openlibrary.org/b/isbn/{clean_isbn}-L.jpg"
        try:
            head = http.head(cover_url, timeout=3)
            content_length = int(head.headers.get('Content-Length', 0))
            if head.status_code != 200 or content_length < 500:
                cover_url = ''       # blank placeholder — treat as no cover
        except Exception:
            cover_url = ''

        # ── Description + Genre (from work) ───────────────────────────────────
        description = ''
        genre       = ''
        works = ol_data.get('works', [])
        if works and isinstance(works[0], dict):
            work_key  = works[0].get('key', '')
            work_data = OpenLibraryService.get_work_details(work_key) if work_key else None
            if work_data:
                desc = work_data.get('description', '')
                if isinstance(desc, dict):
                    description = desc.get('value', '')
                elif isinstance(desc, str):
                    description = desc

                subjects = work_data.get('subjects', [])
                if subjects:
                    genre = subjects[0]

        return jsonify({
            'success':     True,
            'title':       title,
            'author':      author,
            'publisher':   publisher,
            'year':        year,
            'description': description,
            'genre':       genre,
            'cover_url':   cover_url,
        })

    except Exception as e:
        print(f"[FETCH ISBN] Unhandled error for {isbn}: {e}")
        # Always return JSON — never let Flask return an HTML 500
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'})


@admin_bp.route('/api/search-openlibrary')
@login_required
@admin_required
def search_openlibrary():
    from app.services.openlibrary_service import OpenLibraryService

    isbn   = request.args.get('isbn',   '').strip()
    title  = request.args.get('title',  '').strip()
    author = request.args.get('author', '').strip()

    if isbn:
        result = OpenLibraryService.search_by_isbn(isbn)
        if result:
            return jsonify({
                'success':       True,
                'title':         result.get('title', ''),
                'authors':       result.get('authors', []),
                'publishers':    result.get('publishers', []),
                'publish_date':  result.get('publish_date', ''),
                'subjects':      result.get('subjects', []),
                'cover_url':     OpenLibraryService.get_cover_url(isbn=isbn, size='L')
                                 if hasattr(OpenLibraryService, 'get_cover_url') else '',
            })

    if title:
        results = OpenLibraryService.search_by_title(title, author)
        if results:
            formatted = []
            for r in results[:5]:
                formatted.append({
                    'title':             r.get('title', ''),
                    'author':            r.get('author_name', [''])[0] if r.get('author_name') else '',
                    'first_publish_year':r.get('first_publish_year', ''),
                    'isbn':              r.get('isbn', [''])[0] if r.get('isbn') else '',
                    'publisher':         r.get('publisher', [''])[0] if r.get('publisher') else '',
                    'cover_id':          r.get('cover_i', ''),
                })
            return jsonify({'success': True, 'results': formatted})

    return jsonify({'success': False, 'message': 'No results found'})