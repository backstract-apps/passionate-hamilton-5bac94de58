from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class DailyWords(BaseModel):
    word: str
    game_date_dt: Any
    created_at_dt: Optional[Any]=None


class ReadDailyWords(BaseModel):
    word: str
    game_date_dt: Any
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Games(BaseModel):
    user_id: int
    daily_word_id: int
    game_won: Optional[Union[int, float]]=None
    tries_count: Optional[Union[int, float]]=None
    share_token: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadGames(BaseModel):
    user_id: int
    daily_word_id: int
    game_won: Optional[Union[int, float]]=None
    tries_count: Optional[Union[int, float]]=None
    share_token: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Guesses(BaseModel):
    game_id: int
    guess_word: str
    attempt_number: int
    created_at_dt: Optional[Any]=None


class ReadGuesses(BaseModel):
    game_id: int
    guess_word: str
    attempt_number: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserStats(BaseModel):
    user_id: int
    total_games_won: Optional[Union[int, float]]=None
    current_win_streak: Optional[Union[int, float]]=None
    max_win_streak: Optional[Union[int, float]]=None
    updated_at_dt: Optional[Any]=None


class ReadUserStats(BaseModel):
    user_id: int
    total_games_won: Optional[Union[int, float]]=None
    current_win_streak: Optional[Union[int, float]]=None
    max_win_streak: Optional[Union[int, float]]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostGames(BaseModel):
    user_id: Union[int, float] = Field(...)
    daily_word_id: Union[int, float] = Field(...)
    game_won: Optional[Union[int, float]]=None
    tries_count: Optional[Union[int, float]]=None
    share_token: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGamesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    daily_word_id: Union[int, float] = Field(...)
    game_won: Optional[Union[int, float]]=None
    tries_count: Optional[Union[int, float]]=None
    share_token: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostDailyWords(BaseModel):
    word: str = Field(..., max_length=5)
    game_date_dt: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDailyWordsId(BaseModel):
    id: str = Field(..., max_length=100)
    word: str = Field(..., max_length=5)
    game_date_dt: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostGuesses(BaseModel):
    game_id: Union[int, float] = Field(...)
    guess_word: str = Field(..., max_length=5)
    attempt_number: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGuessesId(BaseModel):
    id: str = Field(..., max_length=100)
    game_id: Union[int, float] = Field(...)
    guess_word: str = Field(..., max_length=5)
    attempt_number: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserStats(BaseModel):
    user_id: Union[int, float] = Field(...)
    total_games_won: Optional[Union[int, float]]=None
    current_win_streak: Optional[Union[int, float]]=None
    max_win_streak: Optional[Union[int, float]]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserStatsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    total_games_won: Optional[Union[int, float]]=None
    current_win_streak: Optional[Union[int, float]]=None
    max_win_streak: Optional[Union[int, float]]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetDailyWordsIdQueryParams(BaseModel):
    """Query parameter validation for get_daily_words_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGamesIdQueryParams(BaseModel):
    """Query parameter validation for get_games_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDailyWordsIdQueryParams(BaseModel):
    """Query parameter validation for delete_daily_words_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGamesIdQueryParams(BaseModel):
    """Query parameter validation for delete_games_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGuessesIdQueryParams(BaseModel):
    """Query parameter validation for get_guesses_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserStatsIdQueryParams(BaseModel):
    """Query parameter validation for get_user_stats_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGuessesIdQueryParams(BaseModel):
    """Query parameter validation for delete_guesses_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserStatsIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_stats_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
