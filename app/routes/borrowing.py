# app/routes/borrowing.py
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime, date
from app import db
from app.models.book import Book
from app.models.borrowing import Borrowing

borrowing_bp = Blueprint('borrowing', __name__)

@borrowing_bp.route('/borrow/<int:book_id>', methods=['POST'])
@login_required
def borrow_book(book_id):
    """Borrow a book"""
    book = Book.query.get_or_404(book_id)
    
    if not book.is_available():
        flash('Sorry, this book is currently not available.', 'danger')
        return redirect(url_for('main.dashboard'))

    # Check if already borrowed
    existing = Borrowing.query.filter_by(
        user_id=current_user.user_id,
        book_id=book_id,
        status='borrowed'
    ).first()
    if existing:
        flash('You already have this book borrowed!', 'warning')
        return redirect(url_for('main.dashboard'))

    # Check borrowing limit (max 5 books)
    current_borrowings = Borrowing.query.filter_by(
        user_id=current_user.user_id,
        status='borrowed'
    ).count()
    if current_borrowings >= 5:
        flash('You have reached the maximum borrowing limit (5 books).', 'danger')
        return redirect(url_for('main.dashboard'))

    try:
        borrowing = Borrowing(
            user_id=current_user.user_id,
            book_id=book_id,
            loan_period_days=14
        )
        book.borrow()  # update availability
        db.session.add(borrowing)
        db.session.commit()
        flash(f'Successfully borrowed "{book.title}"! Due date: {borrowing.due_date.strftime("%Y-%m-%d")}', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error borrowing book: {str(e)}', 'danger')
    
    return redirect(url_for('main.dashboard'))


@borrowing_bp.route('/return/<int:borrowing_id>', methods=['POST'])
@login_required
def return_book(borrowing_id):
    """Return a borrowed book"""
    borrowing = Borrowing.query.get_or_404(borrowing_id)
    
    if borrowing.user_id != current_user.user_id:
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('main.dashboard'))

    if borrowing.status == 'returned':
        flash('This book has already been returned.', 'warning')
        return redirect(url_for('main.dashboard'))

    try:
        book = Book.query.get(borrowing.book_id)
        borrowing.return_date = datetime.utcnow().date()
        borrowing.status = 'returned'
        book.return_book()
        db.session.commit()
        flash(f'Successfully returned "{book.title}". Thank you!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error returning book: {str(e)}', 'danger')

    return redirect(url_for('main.dashboard'))


@borrowing_bp.route('/my-books')
@login_required
def my_books():
    """View currently borrowed books"""
    results = db.session.query(Borrowing, Book).join(
        Book, Borrowing.book_id == Book.book_id
    ).filter(
        Borrowing.user_id == current_user.user_id,
        Borrowing.status == 'borrowed'
    ).order_by(Borrowing.borrow_date.desc()).all()

    borrowings = []
    for borrowing, book in results:
        borrowing.book = book  # expose as .book for template consistency
        borrowings.append(borrowing)

    return render_template('my_books.html', borrowings=borrowings, today=date.today())


@borrowing_bp.route('/history')
@login_required
def borrowing_history():
    """View borrowing history"""
    page = request.args.get('page', 1, type=int)

    query = db.session.query(Borrowing, Book).join(
        Book, Borrowing.book_id == Book.book_id
    ).filter(
        Borrowing.user_id == current_user.user_id
    ).order_by(Borrowing.borrow_date.desc())

    pagination = query.paginate(page=page, per_page=20, error_out=False)

    borrowings = []
    for borrowing, book in pagination.items:
        borrowing.book = book  # expose as .book for template consistency
        borrowings.append(borrowing)

    return render_template(
        'borrowing_history.html',
        borrowings=borrowings,
        pagination=pagination,
        today=date.today()
    )