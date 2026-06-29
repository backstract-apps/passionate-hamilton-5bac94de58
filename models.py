from sqlalchemy.ext.declarative import as_declarative, declared_attr
from sqlalchemy.orm import class_mapper
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Time, Float, Text, ForeignKey, JSON, Numeric, Date, \
    TIMESTAMP, UUID, LargeBinary, text as text_sql, Interval
from sqlalchemy.types import Enum
from sqlalchemy.ext.declarative import declarative_base


@as_declarative()
class Base:
    id: int
    __name__: str

    # Auto-generate table name if not provided
    @declared_attr
    def __tablename__(cls):
        return cls.__name__.lower()

    # Generic to_dict() method
    def to_dict(self):
        """
        Converts the SQLAlchemy model instance to a dictionary, ensuring UUID fields are converted to strings.
        """
        result = {}
        for column in class_mapper(self.__class__).columns:
            value = getattr(self, column.key)
                # Handle UUID fields
            if isinstance(value, uuid.UUID):
                value = str(value)
            # Handle datetime fields
            elif isinstance(value, datetime):
                value = value.isoformat()  # Convert to ISO 8601 string
            # Handle Decimal fields
            elif isinstance(value, Decimal):
                value = float(value)

            result[column.key] = value
        return result




class DailyWords(Base):
    __tablename__ = "daily_words"

    id = Column(Integer, primary_key=True, autoincrement=True)
    word = Column(String)
    game_date_dt = Column(DateTime, server_default=text_sql("now()"))
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Games(Base):
    __tablename__ = "games"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer)
    daily_word_id = Column(Integer)
    game_won = Column(Integer, nullable=True)
    tries_count = Column(Integer, nullable=True)
    share_token = Column(String, nullable=True)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Guesses(Base):
    __tablename__ = "guesses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    game_id = Column(Integer)
    guess_word = Column(String)
    attempt_number = Column(Integer)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class UserStats(Base):
    __tablename__ = "user_stats"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer)
    total_games_won = Column(Integer, nullable=True)
    current_win_streak = Column(Integer, nullable=True)
    max_win_streak = Column(Integer, nullable=True)
    updated_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Users(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String)
    password = Column(String)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


