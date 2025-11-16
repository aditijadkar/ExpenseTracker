from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey
from extensions import db

class Transaction(db.Model):
    id = Column(Integer, primary_key=True)
    title = Column(String(150), nullable=False)
    amount = Column(Float, nullable=False)
    category = Column(String(100), nullable=False)
    date = Column(Date, nullable=False)
    type = Column(String(10), nullable=False)  # 'income' or 'expense'
    user_id = Column(Integer, ForeignKey('user.id'), nullable=False) 