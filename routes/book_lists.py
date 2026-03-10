# app/routes/book_lists.py
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models.book_list import BookList, BookListItem
from app.models.book import Book

book_lists_bp = Blueprint('book_lists', __name__)

@book_lists_bp.route('/my-lists')
@login_required
def my_lists():
    """View user's book lists"""
    lists = BookList.query.filter_by(user_id=current_user.user_id).order_by(
        BookList.created_date.desc()
    ).all()
    
    # Get book count for each list
    for book_list in lists:
        book_list.book_count = BookListItem.query.filter_by(list_id=book_list.list_id).count()
    
    return render_template('book_lists/my_lists.html', lists=lists)

@book_lists_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_list():
    """Create a new book list"""
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        is_public = request.form.get('is_public') == 'on'
        
        if not name:
            flash('List name is required', 'danger')
            return redirect(url_for('book_lists.create_list'))
        
        book_list = BookList(
            user_id=current_user.user_id,
            name=name,
            description=description,
            is_public=is_public
        )
        
        db.session.add(book_list)
        db.session.commit()
        
        flash(f'List "{name}" created successfully!', 'success')
        return redirect(url_for('book_lists.view_list', list_id=book_list.list_id))
    
    return render_template('book_lists/create_list.html')

@book_lists_bp.route('/list/<int:list_id>')
@login_required
def view_list(list_id):
    """View a specific book list"""
    book_list = BookList.query.get_or_404(list_id)
    
    # Check permissions
    if book_list.user_id != current_user.user_id and not book_list.is_public:
        flash('You do not have permission to view this list', 'danger')
        return redirect(url_for('book_lists.my_lists'))
    
    # Get books in list with explicit join
    items_query = db.session.query(BookListItem, Book).join(
        Book, BookListItem.book_id == Book.book_id
    ).filter(
        BookListItem.list_id == list_id
    ).order_by(BookListItem.added_date.desc()).all()
    
    items = []
    for item, book in items_query:
        item.book = book
        items.append(item)
    
    return render_template('book_lists/view_list.html', book_list=book_list, items=items)

@book_lists_bp.route('/add-book/<int:book_id>', methods=['POST'])
@login_required
def add_book_to_list(book_id):
    """Add a book to a list"""
    list_id = request.form.get('list_id')
    note = request.form.get('note', '')
    
    if not list_id:
        flash('Please select a list', 'danger')
        return redirect(url_for('main.book_detail', book_id=book_id))
    
    book_list = BookList.query.get_or_404(list_id)
    
    # Check ownership
    if book_list.user_id != current_user.user_id:
        flash('You do not have permission to modify this list', 'danger')
        return redirect(url_for('main.book_detail', book_id=book_id))
    
    # Check if book already in list
    existing = BookListItem.query.filter_by(
        list_id=list_id,
        book_id=book_id
    ).first()
    
    if existing:
        flash('Book is already in this list', 'warning')
        return redirect(url_for('main.book_detail', book_id=book_id))
    
    # Add book to list
    item = BookListItem(
        list_id=list_id,
        book_id=book_id,
        note=note
    )
    
    db.session.add(item)
    db.session.commit()
    
    book = Book.query.get(book_id)
    flash(f'"{book.title}" added to "{book_list.name}"!', 'success')
    return redirect(url_for('main.book_detail', book_id=book_id))

@book_lists_bp.route('/remove-book/<int:item_id>', methods=['POST'])
@login_required
def remove_book_from_list(item_id):
    """Remove a book from a list"""
    item = BookListItem.query.get_or_404(item_id)
    book_list = BookList.query.get(item.list_id)
    
    # Check ownership
    if book_list.user_id != current_user.user_id:
        flash('You do not have permission to modify this list', 'danger')
        return redirect(url_for('book_lists.my_lists'))
    
    db.session.delete(item)
    db.session.commit()
    
    flash('Book removed from list', 'success')
    return redirect(url_for('book_lists.view_list', list_id=book_list.list_id))

@book_lists_bp.route('/delete/<int:list_id>', methods=['POST'])
@login_required
def delete_list(list_id):
    """Delete a book list"""
    book_list = BookList.query.get_or_404(list_id)
    
    # Check ownership
    if book_list.user_id != current_user.user_id:
        flash('You do not have permission to delete this list', 'danger')
        return redirect(url_for('book_lists.my_lists'))
    
    # Delete all items first
    BookListItem.query.filter_by(list_id=list_id).delete()
    
    # Delete the list
    db.session.delete(book_list)
    db.session.commit()
    
    flash(f'List "{book_list.name}" deleted successfully', 'success')
    return redirect(url_for('book_lists.my_lists'))

@book_lists_bp.route('/public')
def public_lists():
    """View public book lists"""
    lists = BookList.query.filter_by(is_public=True).order_by(
        BookList.created_date.desc()
    ).all()
    
    # Get book count and user info for each list
    for book_list in lists:
        book_list.book_count = BookListItem.query.filter_by(list_id=book_list.list_id).count()
    
    return render_template('book_lists/public_lists.html', lists=lists)