from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models.transaction import Transaction
from extensions import db
from datetime import date, datetime, timedelta
from collections import defaultdict
import calendar

main_bp = Blueprint('main', __name__)

def get_time_filter(period):
    today = date.today()
    if period == 'week':
        start = today - timedelta(days=today.weekday())
    elif period == 'month':
        start = today.replace(day=1)
    elif period == 'year':
        start = today.replace(month=1, day=1)
    else:
        start = None
    return start

@main_bp.route('/')
@login_required
def dashboard():
    category = request.args.get('category', 'all')
    period = request.args.get('period', 'all')
    query = Transaction.query.filter_by(user_id=current_user.id)
    if category != 'all':
        query = query.filter_by(category=category)
    if period != 'all':
        start = get_time_filter(period)
        if start:
            query = query.filter(Transaction.date >= start)
    transactions = query.order_by(Transaction.date.desc()).all()
    income = sum(t.amount for t in transactions if t.type == 'income')
    expense = sum(t.amount for t in transactions if t.type == 'expense')
    categories = db.session.query(Transaction.category).filter_by(user_id=current_user.id).distinct().all()
    categories = [c[0] for c in categories]

    # Monthly cumulative savings trend (last 12 months)
    monthly_income = {}
    monthly_expense = {}
    month_labels = []
    today = date.today().replace(day=1)
    for i in range(11, -1, -1):
        month = (today - timedelta(days=30*i)).replace(day=1)
        label = month.strftime('%b %Y')
        month_labels.append(label)
        monthly_income[label] = 0.0
        monthly_expense[label] = 0.0
    for t in transactions:
        month_label = t.date.strftime('%b %Y')
        if month_label in monthly_income:
            if t.type == 'income':
                monthly_income[month_label] += t.amount
            elif t.type == 'expense':
                monthly_expense[month_label] += t.amount
    savings_data = []
    running_total = 0.0
    for label in month_labels:
        running_total += monthly_income[label] - monthly_expense[label]
        savings_data.append(running_total)

    # Pie chart: only expense categories
    category_totals = defaultdict(float)
    for t in transactions:
        if t.type == 'expense':
            category_totals[t.category] += t.amount
    cat_labels = list(category_totals.keys())
    cat_data = [category_totals[cat] for cat in cat_labels]

    # Donut chart: Expenses vs. Savings for the selected period/month
    donut_labels = ['Expenses', 'Savings']
    donut_data = [expense, max(income - expense, 0)]

    # Overspending notification (default threshold $500 per category per month)
    threshold = 500
    this_month = date.today().replace(day=1)
    overspending_categories = []
    for cat in categories:
        total = db.session.query(db.func.sum(Transaction.amount)).filter_by(user_id=current_user.id, category=cat, type='expense').filter(Transaction.date >= this_month).scalar() or 0
        if total > threshold:
            overspending_categories.append({'category': cat, 'total': total})

    return render_template(
        'dashboard.html',
        transactions=transactions,
        income=income,
        expense=expense,
        categories=categories,
        selected_category=category,
        selected_period=period,
        month_labels=month_labels,
        savings_data=savings_data,
        cat_labels=cat_labels,
        cat_data=cat_data,
        donut_labels=donut_labels,
        donut_data=donut_data,
        overspending_categories=overspending_categories,
        threshold=threshold
    )

@main_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_transaction():
    if request.method == 'POST':
        title = request.form['title']
        amount = float(request.form['amount'])
        category = request.form['category']
        t_type = request.form['type']
        date_str = request.form.get('date')
        if date_str:
            t_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        else:
            t_date = date.today()
        new_t = Transaction(title=title, amount=amount, category=category, type=t_type, date=t_date, user_id=current_user.id)
        db.session.add(new_t)
        db.session.commit()
        flash('Transaction added!')
        return redirect(url_for('main.dashboard'))
    return render_template('add_transaction.html')

@main_bp.route('/transactions')
@login_required
def view_transactions():
    category = request.args.get('category', 'all')
    period = request.args.get('period', 'all')
    query = Transaction.query.filter_by(user_id=current_user.id)
    if category != 'all':
        query = query.filter_by(category=category)
    if period != 'all':
        start = get_time_filter(period)
        if start:
            query = query.filter(Transaction.date >= start)
    transactions = query.order_by(Transaction.date.desc()).all()
    categories = db.session.query(Transaction.category).filter_by(user_id=current_user.id).distinct().all()
    categories = [c[0] for c in categories]
    return render_template('transactions.html', transactions=transactions, categories=categories, selected_category=category, selected_period=period)

@main_bp.route('/edit/<int:transaction_id>', methods=['GET', 'POST'])
@login_required
def edit_transaction(transaction_id):
    transaction = Transaction.query.filter_by(id=transaction_id, user_id=current_user.id).first_or_404()
    if request.method == 'POST':
        transaction.title = request.form['title']
        transaction.amount = float(request.form['amount'])
        transaction.category = request.form['category']
        transaction.type = request.form['type']
        date_str = request.form.get('date')
        if date_str:
            transaction.date = datetime.strptime(date_str, '%Y-%m-%d').date()
        db.session.commit()
        flash('Transaction updated!')
        return redirect(url_for('main.view_transactions'))
    return render_template('edit_transaction.html', transaction=transaction)

@main_bp.route('/delete/<int:transaction_id>', methods=['POST'])
@login_required
def delete_transaction(transaction_id):
    transaction = Transaction.query.filter_by(id=transaction_id, user_id=current_user.id).first_or_404()
    db.session.delete(transaction)
    db.session.commit()
    flash('Transaction deleted!')
    return redirect(url_for('main.view_transactions')) 