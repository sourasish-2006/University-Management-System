"""Shared Flask extensions initialized without binding to a specific app instance."""

from typing import TYPE_CHECKING, Any, ClassVar

from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Typed declarative base compatible with Flask-SQLAlchemy 3.1+ and static analyzers."""

    if TYPE_CHECKING:
        query: ClassVar[Any]

        def __init__(self, **kwargs: Any) -> None:
            pass


db = SQLAlchemy(model_class=Base)
migrate = Migrate()
cors = CORS()
limiter = Limiter(key_func=get_remote_address, default_limits=[])

# Use db.Model at runtime so Flask-SQLAlchemy attaches `.query`, and Base for type checking.
if TYPE_CHECKING:
    class BaseModel(Base):
        pass
else:
    BaseModel = db.Model
