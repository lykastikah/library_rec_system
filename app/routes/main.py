# app/routes/main.py
from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from flask_login import login_required, current_user
from app import db
from app.models.book import Book
from datetime import datetime, timedelta, date
import hashlib

main_bp = Blueprint('main', __name__)


# ── Book of the Day helper ────────────────────────────────────────────────────

def get_book_of_day():
    """
    Returns a deterministic Book of the Day that changes daily.
    Uses today's ISO date as a seed — no extra DB column needed.
    Prefers available books so the user can actually borrow it.
    """
    today_str = date.today().isoformat()
    seed      = int(hashlib.md5(today_str.encode()).hexdigest(), 16)

    all_books = Book.query.all()
    available = [b for b in all_books if b.is_available()]
    pool      = available if available else all_books

    return pool[seed % len(pool)] if pool else None


# ── Index ─────────────────────────────────────────────────────────────────────

@main_bp.route('/')
def index():
    from app.models.user import User
    from app.models.borrowing import Borrowing

    total_books  = Book.query.count()
    total_users  = User.query.count()
    total_genres = db.session.query(Book.genre).distinct().filter(Book.genre.isnot(None)).count()
    books_borrowed = Borrowing.query.count()

    thirty_days_ago = datetime.utcnow() - timedelta(days=30)

    trending_books_query = db.session.query(
        Book,
        db.func.count(Borrowing.borrowing_id).label('borrow_count')
    ).join(Borrowing).filter(
        Borrowing.borrow_date >= thirty_days_ago.date()
    ).group_by(Book.book_id).order_by(
        db.desc('borrow_count')
    ).limit(6).all()

    trending_books = []
    for book, count in trending_books_query:
        book.borrow_count = count
        trending_books.append(book)

    recent_books = Book.query.order_by(Book.book_id.desc()).limit(6).all()

    popular_genres = db.session.query(
        Book.genre.label('name'),
        db.func.count(Book.book_id).label('count')
    ).filter(Book.genre.isnot(None)).group_by(Book.genre).order_by(
        db.desc('count')
    ).limit(10).all()

    stats = {
        'total_books':    total_books,
        'total_users':    total_users,
        'total_genres':   total_genres,
        'books_borrowed': books_borrowed,
    }

    return render_template('index.html',
                           stats=stats,
                           trending_books=trending_books,
                           recent_books=recent_books,
                           popular_genres=popular_genres)


# ── Search suggestions API ────────────────────────────────────────────────────

@main_bp.route('/api/search-suggestions')
def search_suggestions():
    query = request.args.get('q', '').strip()

    if len(query) < 2:
        return jsonify({'results': []})

    books = Book.query.filter(
        db.or_(
            Book.title.ilike(f'%{query}%'),
            Book.author.ilike(f'%{query}%')
        )
    ).limit(5).all()

    results = [{
        'book_id':   book.book_id,
        'title':     book.title,
        'author':    book.author,
        'cover_url': book.cover_image_url,
    } for book in books]

    return jsonify({'results': results})


# ── Catalog ───────────────────────────────────────────────────────────────────

@main_bp.route('/catalog')
def catalog():
    page  = request.args.get('page',  1,  type=int)
    genre = request.args.get('genre', '').strip()
    sort  = request.args.get('sort',  'title').strip()

    query = Book.query

    if genre:
        query = query.filter(Book.genre == genre)

    if sort == 'author':
        query = query.order_by(Book.author)
    elif sort == 'year':
        query = query.order_by(Book.publication_year.desc())
    elif sort == 'popular':
        from app.models.borrowing import Borrowing
        query = query.outerjoin(Borrowing).group_by(Book.book_id).order_by(
            db.func.count(Borrowing.borrowing_id).desc()
        )
    else:
        query = query.order_by(Book.title)

    pagination = query.paginate(page=page, per_page=24, error_out=False)

    genres = db.session.query(Book.genre).distinct().filter(Book.genre.isnot(None)).all()
    genre_list = sorted([g[0] for g in genres if g[0]])

    return render_template('catalog.html',
                           books=pagination.items,
                           pagination=pagination,
                           genres=genre_list,
                           selected_genre=genre,
                           sort=sort)


# ── Book detail ───────────────────────────────────────────────────────────────

@main_bp.route('/catalog/<int:book_id>')
def book_detail(book_id):
    from app.models.borrowing import Borrowing
    from app.models.rating    import Rating
    from app.models.book_list import BookList

    book = Book.query.get_or_404(book_id)

    borrow_count       = Borrowing.query.filter_by(book_id=book_id).count()
    currently_borrowed = Borrowing.query.filter_by(book_id=book_id, status='borrowed').count()

    ratings       = Rating.query.filter_by(book_id=book_id).order_by(Rating.rating_date.desc()).all()
    total_ratings = len(ratings)
    average_rating = sum(r.rating for r in ratings) / total_ratings if total_ratings > 0 else None

    user_has_borrowed = False
    user_rating       = None
    user_lists        = []

    if current_user.is_authenticated:
        user_has_borrowed = Borrowing.query.filter_by(
            user_id=current_user.user_id, book_id=book_id
        ).first() is not None

        user_rating = Rating.query.filter_by(
            user_id=current_user.user_id, book_id=book_id
        ).first()

        user_lists = BookList.query.filter_by(user_id=current_user.user_id).all()

    similar_books = []
    if book.genre:
        similar_books = Book.query.filter(
            Book.genre == book.genre,
            Book.book_id != book_id
        ).limit(6).all()

    return render_template('book_detail.html',
                           book=book,
                           borrow_count=borrow_count,
                           currently_borrowed=currently_borrowed,
                           similar_books=similar_books,
                           ratings=ratings,
                           total_ratings=total_ratings,
                           average_rating=average_rating,
                           user_has_borrowed=user_has_borrowed,
                           user_rating=user_rating,
                           user_lists=user_lists)


# ── Search results ────────────────────────────────────────────────────────────

@main_bp.route('/catalog/search')
def search():
    query = request.args.get('q', '').strip()

    if not query:
        return redirect(url_for('main.catalog'))

    books = Book.query.filter(
        db.or_(
            Book.title.ilike(f'%{query}%'),
            Book.author.ilike(f'%{query}%')
        )
   ).order_by(Book.title).all()
    return render_template('search_results.html',
                           books=books,
                           search_query=query)


# ── Dashboard ─────────────────────────────────────────────────────────────────

@main_bp.route('/dashboard')
@login_required
def dashboard():
    from app.models.borrowing      import Borrowing
    from app.models.recommendation import Recommendation

    today = datetime.now()   # datetime (not date) so template can use .hour for greeting

    # Current borrowings
    current_borrowings_query = db.session.query(Borrowing, Book).join(
        Book, Borrowing.book_id == Book.book_id
    ).filter(
        Borrowing.user_id == current_user.user_id,
        Borrowing.status  == 'borrowed'
    ).all()

    current_borrowings_list = []
    for borrowing, book in current_borrowings_query:
        borrowing.book_info = {
            'book_id':        book.book_id,
            'title':          book.title,
            'author':         book.author,
            'cover_image_url': book.cover_image_url,
        }
        current_borrowings_list.append(borrowing)

    total_borrowings = Borrowing.query.filter_by(
        user_id=current_user.user_id
    ).count()

    # Recommendations
    recommendations_query = db.session.query(Recommendation, Book).join(
        Book, Recommendation.book_id == Book.book_id
    ).filter(
        Recommendation.user_id == current_user.user_id
    ).order_by(Recommendation.score.desc()).limit(10).all()

    recommendations = []
    for rec, book in recommendations_query:
        rec.book = book
        recommendations.append(rec)

    # Favourite genres
    favorite_genres = db.session.query(
        Book.genre.label('name'),
        db.func.count(Borrowing.borrowing_id).label('count')
    ).join(Borrowing).filter(
        Borrowing.user_id == current_user.user_id,
        Book.genre.isnot(None)
    ).group_by(Book.genre).order_by(
        db.desc('count')
    ).limit(6).all()

    stats = {
        'current_borrowings': len(current_borrowings_list),
        'total_borrowings':   total_borrowings,
        'recommendations':    len(recommendations),
    }

    # ── NEW: Book of the Day ─────────────────────────────────────────────────
    book_of_day = get_book_of_day()

    # ── NEW: Default annual reading goal (user overrides in browser) ─────────
    reading_goal = 12

    return render_template('dashboard.html',
                           stats=stats,
                           current_borrowings=current_borrowings_list,
                           recommendations=recommendations,
                           favorite_genres=favorite_genres,
                           today=today,
                           book_of_day=book_of_day,
                           reading_goal=reading_goal)


# ── Recommendations page ──────────────────────────────────────────────────────

@main_bp.route('/recommendations')
@login_required
def recommendations():
    from app.models.borrowing      import Borrowing
    from app.models.recommendation import Recommendation

    recommendations_query = db.session.query(Recommendation, Book).join(
        Book, Recommendation.book_id == Book.book_id
    ).filter(
        Recommendation.user_id == current_user.user_id
    ).order_by(Recommendation.score.desc()).limit(12).all()

    recommendations = []
    for rec, book in recommendations_query:
        rec.book = book
        recommendations.append(rec)

    if recommendations:
        avg_score = sum(rec.score for rec in recommendations) / len(recommendations)
        max_score = max(rec.score for rec in recommendations)
        match_score = int((avg_score / max_score) * 100) if max_score > 0 else 0
    else:
        match_score = 0

    favorite_genres = db.session.query(
        Book.genre.label('name'),
        db.func.count(Borrowing.borrowing_id).label('count')
    ).join(Borrowing).filter(
        Borrowing.user_id == current_user.user_id,
        Book.genre.isnot(None)
    ).group_by(Book.genre).order_by(
        db.desc('count')
    ).limit(5).all()

    return render_template('recommendations.html',
                           recommendations=recommendations,
                           favorite_genres=favorite_genres,
                           similar_users_count=5,
                           match_score=match_score)


# ── Regenerate recommendations ────────────────────────────────────────────────

@main_bp.route('/recommendations/regenerate', methods=['POST'])
@login_required
def regenerate_recommendations():
    from app.services.knn_recommender import KNNRecommender

    try:
        recommender = KNNRecommender(k=5)
        recommender.fit()
        recommender.generate_for_user(current_user.user_id, n_recommendations=12, save=True)
        flash('✨ Recommendations refreshed successfully!', 'success')
    except Exception as e:
        flash(f'Error regenerating recommendations: {str(e)}', 'danger')

    return redirect(url_for('main.recommendations'))


# ── Static / info pages ───────────────────────────────────────────────────────

@main_bp.route('/faq')
def faq():
    from app.models.user import User
    stats = {
        'total_books':  Book.query.count(),
        'total_users':  User.query.count(),
        'total_genres': db.session.query(Book.genre).distinct().filter(Book.genre.isnot(None)).count(),
    }
    return render_template('faq.html', stats=stats)


@main_bp.route('/support')
def support():
    return render_template('support.html')


@main_bp.route('/contact')
def contact():
    return redirect(url_for('main.support'))


@main_bp.route('/privacy')
def privacy():
    flash('Privacy policy page coming soon!', 'info')
    return redirect(url_for('main.index'))


@main_bp.route('/terms')
def terms():
    flash('Terms of service page coming soon!', 'info')
    return redirect(url_for('main.index'))