from flask_login import UserMixin
from sqlalchemy.orm import relationship
from sqlalchemy import Column, Integer, String
from extensions import db

class User(db.Model, UserMixin):
    id = Column(Integer, primary_key=True)
    username = Column(String(150), nullable=False, unique=True)
    email = Column(String(150), nullable=False, unique=True)
    password_hash = Column(String(256), nullable=False)
    transactions = relationship('Transaction', backref='user', lazy=True) 