from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models.transaction import Transaction
from extensions import db
from datetime import date, datetime, timedelta
from sqlalchemy.exc import IntegrityError

api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.route('/transactions', methods=['GET'])
@login_required
def get_transactions():
    """Get all transactions for the current user"""
    try:
        category = request.args.get('category', 'all')
        period = request.args.get('period', 'all')
        
        query = Transaction.query.filter_by(user_id=current_user.id)
        
        if category != 'all':
            query = query.filter_by(category=category)
        
        if period != 'all':
            today = date.today()
            if period == 'week':
                start = today - timedelta(days=today.weekday())
            elif period == 'month':
                start = today.replace(day=1)
            elif period == 'year':
                start = today.replace(month=1, day=1)
            else:
                start = None
            
            if start:
                query = query.filter(Transaction.date >= start)
        
        transactions = query.order_by(Transaction.date.desc()).all()
        
        transactions_data = []
        for transaction in transactions:
            transactions_data.append({
                'id': transaction.id,
                'title': transaction.title,
                'amount': transaction.amount,
                'category': transaction.category,
                'type': transaction.type,
                'date': transaction.date.isoformat(),
                'user_id': transaction.user_id
            })
        
        return jsonify({
            'success': True,
            'transactions': transactions_data,
            'count': len(transactions_data)
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_bp.route('/transactions/<int:transaction_id>', methods=['GET'])
@login_required
def get_transaction(transaction_id):
    """Get a specific transaction by ID"""
    try:
        transaction = Transaction.query.filter_by(id=transaction_id, user_id=current_user.id).first()
        
        if not transaction:
            return jsonify({
                'success': False,
                'error': 'Transaction not found'
            }), 404
        
        transaction_data = {
            'id': transaction.id,
            'title': transaction.title,
            'amount': transaction.amount,
            'category': transaction.category,
            'type': transaction.type,
            'date': transaction.date.isoformat(),
            'user_id': transaction.user_id
        }
        
        return jsonify({
            'success': True,
            'transaction': transaction_data
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_bp.route('/transactions', methods=['POST'])
@login_required
def create_transaction():
    """Create a new transaction"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400
        
        # Validate required fields
        required_fields = ['title', 'amount', 'category', 'type']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }), 400
        
        # Validate transaction type
        if data['type'] not in ['income', 'expense']:
            return jsonify({
                'success': False,
                'error': 'Type must be either "income" or "expense"'
            }), 400
        
        # Parse date
        transaction_date = date.today()
        if 'date' in data and data['date']:
            try:
                transaction_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
            except ValueError:
                return jsonify({
                    'success': False,
                    'error': 'Invalid date format. Use YYYY-MM-DD'
                }), 400
        
        # Create new transaction
        new_transaction = Transaction(
            title=data['title'],
            amount=float(data['amount']),
            category=data['category'],
            type=data['type'],
            date=transaction_date,
            user_id=current_user.id
        )
        
        db.session.add(new_transaction)
        db.session.commit()
        
        transaction_data = {
            'id': new_transaction.id,
            'title': new_transaction.title,
            'amount': new_transaction.amount,
            'category': new_transaction.category,
            'type': new_transaction.type,
            'date': new_transaction.date.isoformat(),
            'user_id': new_transaction.user_id
        }
        
        return jsonify({
            'success': True,
            'message': 'Transaction created successfully',
            'transaction': transaction_data
        }), 201
        
    except ValueError as e:
        return jsonify({
            'success': False,
            'error': 'Invalid amount value'
        }), 400
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': 'Database error occurred'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_bp.route('/transactions/<int:transaction_id>', methods=['PUT'])
@login_required
def update_transaction(transaction_id):
    """Update an existing transaction"""
    try:
        transaction = Transaction.query.filter_by(id=transaction_id, user_id=current_user.id).first()
        
        if not transaction:
            return jsonify({
                'success': False,
                'error': 'Transaction not found'
            }), 404
        
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400
        
        # Update fields if provided
        if 'title' in data:
            transaction.title = data['title']
        if 'amount' in data:
            try:
                transaction.amount = float(data['amount'])
            except ValueError:
                return jsonify({
                    'success': False,
                    'error': 'Invalid amount value'
                }), 400
        if 'category' in data:
            transaction.category = data['category']
        if 'type' in data:
            if data['type'] not in ['income', 'expense']:
                return jsonify({
                    'success': False,
                    'error': 'Type must be either "income" or "expense"'
                }), 400
            transaction.type = data['type']
        if 'date' in data and data['date']:
            try:
                transaction.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
            except ValueError:
                return jsonify({
                    'success': False,
                    'error': 'Invalid date format. Use YYYY-MM-DD'
                }), 400
        
        db.session.commit()
        
        transaction_data = {
            'id': transaction.id,
            'title': transaction.title,
            'amount': transaction.amount,
            'category': transaction.category,
            'type': transaction.type,
            'date': transaction.date.isoformat(),
            'user_id': transaction.user_id
        }
        
        return jsonify({
            'success': True,
            'message': 'Transaction updated successfully',
            'transaction': transaction_data
        }), 200
        
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': 'Database error occurred'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_bp.route('/transactions/<int:transaction_id>', methods=['DELETE'])
@login_required
def delete_transaction(transaction_id):
    """Delete a transaction"""
    try:
        transaction = Transaction.query.filter_by(id=transaction_id, user_id=current_user.id).first()
        
        if not transaction:
            return jsonify({
                'success': False,
                'error': 'Transaction not found'
            }), 404
        
        db.session.delete(transaction)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Transaction deleted successfully'
        }), 200
        
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': 'Database error occurred'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_bp.route('/dashboard', methods=['GET'])
@login_required
def get_dashboard_data():
    """Get dashboard summary data"""
    try:
        category = request.args.get('category', 'all')
        period = request.args.get('period', 'all')
        
        query = Transaction.query.filter_by(user_id=current_user.id)
        
        if category != 'all':
            query = query.filter_by(category=category)
        
        if period != 'all':
            today = date.today()
            if period == 'week':
                start = today - timedelta(days=today.weekday())
            elif period == 'month':
                start = today.replace(day=1)
            elif period == 'year':
                start = today.replace(month=1, day=1)
            else:
                start = None
            
            if start:
                query = query.filter(Transaction.date >= start)
        
        transactions = query.all()
        
        income = sum(t.amount for t in transactions if t.type == 'income')
        expense = sum(t.amount for t in transactions if t.type == 'expense')
        
        # Get categories
        categories = db.session.query(Transaction.category).filter_by(user_id=current_user.id).distinct().all()
        categories = [c[0] for c in categories]
        
        # Category totals for expenses
        category_totals = {}
        for t in transactions:
            if t.type == 'expense':
                if t.category not in category_totals:
                    category_totals[t.category] = 0
                category_totals[t.category] += t.amount
        
        return jsonify({
            'success': True,
            'summary': {
                'total_income': income,
                'total_expense': expense,
                'net_savings': income - expense,
                'transaction_count': len(transactions)
            },
            'categories': categories,
            'category_totals': category_totals
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500 