"""
Peewee database setup and shared base model.
"""
from peewee import Model, Proxy


# Database proxy is initialized in app factory.
db = Proxy()


class BaseModel(Model):
    """Base model that binds all models to the shared database proxy."""

    class Meta:
        database = db
