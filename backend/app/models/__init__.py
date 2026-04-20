"""Models module - Peewee models"""
from .base import db
from .user import User
from .opportunity import Opportunity

__all__ = ['User', 'Opportunity', 'db']
