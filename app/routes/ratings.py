# app/routes/ratings.py
from flask import Blueprint, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models.book import Book
from app.models.rating import Rating
from app.models.borrowing import Borrowing

ratings_bp = Blueprint('ratings', __name__)


@ratings_bp.route('/book/<int:book_id>/rate', methods=['POST'])
@login_required
def rate_book(book_id):
    book = Book.query.get_or_404(book_id)

    rating_value = request.form.get('rating', type=int)
    review_text = request.form.get('review', '').strip()

    # Validate rating value
    if rating_value is None or rating_value < 1 or rating_value > 5:
        flash('Please provide a valid rating (1–5 stars).', 'danger')
        return redirect(url_for('main.book_detail', book_id=book_id))

    # Ensure user has actually borrowed this book
    has_borrowed = Borrowing.query.filter(
        Borrowing.user_id == current_user.user_id,
        Borrowing.book_id == book_id,
        Borrowing.status.in_(('borrowed', 'returned'))
    ).first()

    if not has_borrowed:
        flash('You can only rate books you have borrowed.', 'warning')
        return redirect(url_for('main.book_detail', book_id=book_id))

    try:
        existing_rating = Rating.query.filter_by(
            user_id=current_user.user_id,
            book_id=book_id
        ).first()

        if existing_rating:
            existing_rating.rating = rating_value
            existing_rating.review = review_text or existing_rating.review
            flash('Your rating has been updated.', 'success')
        else:
            new_rating = Rating(
                user_id=current_user.user_id,
                book_id=book_id,
                rating=rating_value,
                review=review_text,
                helpful_count=0
            )
            db.session.add(new_rating)
            flash('Thank you for rating this book!', 'success')

        db.session.commit()

    except Exception as e:
        db.session.rollback()
        flash('Error saving your rating. Please try again.', 'danger')

    return redirect(url_for('main.book_detail', book_id=book_id))


@ratings_bp.route('/rating/<int:rating_id>/helpful', methods=['POST'])
@login_required
def mark_helpful(rating_id):
    rating = Rating.query.get_or_404(rating_id)

    try:
        rating.helpful_count = (rating.helpful_count or 0) + 1
        db.session.commit()
        return jsonify({'success': True, 'helpful_count': rating.helpful_count})

    except Exception:
        db.session.rollback()
        return jsonify({'success': False}), 500


@ratings_bp.route('/rating/<int:rating_id>/delete', methods=['POST'])
@login_required
def delete_rating(rating_id):
    rating = Rating.query.get_or_404(rating_id)

    if rating.user_id != current_user.user_id:
        flash('You can only delete your own ratings.', 'danger')
        return redirect(url_for('main.book_detail', book_id=rating.book_id))

    try:
        book_id = rating.book_id
        db.session.delete(rating)
        db.session.commit()
        flash('Your rating has been deleted.', 'info')

    except Exception:
        db.session.rollback()
        flash('Error deleting rating.', 'danger')

    return redirect(url_for('main.book_detail', book_id=book_id))