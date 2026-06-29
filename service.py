from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_daily_words(
    request: Request,
    db: Session,
):

    query = db.query(models.DailyWords)

    daily_words_all = query.all()
    daily_words_all = (
        [new_data.to_dict() for new_data in daily_words_all]
        if daily_words_all
        else daily_words_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"daily_words_all": daily_words_all},
    }
    return res


async def get_daily_words_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DailyWords)
    query = query.filter(and_(models.DailyWords.id == id))

    daily_words_one = query.first()

    daily_words_one = (
        (
            daily_words_one.to_dict()
            if hasattr(daily_words_one, "to_dict")
            else vars(daily_words_one)
        )
        if daily_words_one
        else daily_words_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"daily_words_one": daily_words_one},
    }
    return res


async def get_games(
    request: Request,
    db: Session,
):

    query = db.query(models.Games)

    games_all = query.all()
    games_all = (
        [new_data.to_dict() for new_data in games_all] if games_all else games_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"games_all": games_all},
    }
    return res


async def get_games_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Games)
    query = query.filter(and_(models.Games.id == id))

    games_one = query.first()

    games_one = (
        (games_one.to_dict() if hasattr(games_one, "to_dict") else vars(games_one))
        if games_one
        else games_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"games_one": games_one},
    }
    return res


async def post_games(
    request: Request,
    db: Session,
    raw_data: schemas.PostGames,
):
    user_id: Union[int, float] = raw_data.user_id
    daily_word_id: Union[int, float] = raw_data.daily_word_id
    game_won: Union[int, float] = raw_data.game_won
    tries_count: Union[int, float] = raw_data.tries_count
    share_token: str = raw_data.share_token
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "game_won": game_won,
        "share_token": share_token,
        "tries_count": tries_count,
        "created_at_dt": created_at_dt,
        "daily_word_id": daily_word_id,
    }
    new_games = models.Games(**record_to_be_added)
    db.add(new_games)
    db.commit()
    db.refresh(new_games)
    games_inserted_record = new_games.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"games_inserted_record": games_inserted_record},
    }
    return res


async def put_games_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGamesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    daily_word_id: Union[int, float] = raw_data.daily_word_id
    game_won: Union[int, float] = raw_data.game_won
    tries_count: Union[int, float] = raw_data.tries_count
    share_token: str = raw_data.share_token
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Games)
    query = query.filter(and_(models.Games.id == id))
    games_edited_record = query.first()

    if games_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "game_won": game_won,
            "share_token": share_token,
            "tries_count": tries_count,
            "created_at_dt": created_at_dt,
            "daily_word_id": daily_word_id,
        }.items():
            setattr(games_edited_record, key, value)

        db.commit()

        db.refresh(games_edited_record)

        games_edited_record = (
            games_edited_record.to_dict()
            if hasattr(games_edited_record, "to_dict")
            else vars(games_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"games_edited_record": games_edited_record},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def post_daily_words(
    request: Request,
    db: Session,
    raw_data: schemas.PostDailyWords,
):
    word: str = raw_data.word
    game_date_dt: str = convert_to_datetime(raw_data.game_date_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "word": word,
        "game_date_dt": game_date_dt,
        "created_at_dt": created_at_dt,
    }
    new_daily_words = models.DailyWords(**record_to_be_added)
    db.add(new_daily_words)
    db.commit()
    db.refresh(new_daily_words)
    daily_words_inserted_record = new_daily_words.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"daily_words_inserted_record": daily_words_inserted_record},
    }
    return res


async def put_daily_words_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDailyWordsId,
):
    id: str = raw_data.id
    word: str = raw_data.word
    game_date_dt: str = convert_to_datetime(raw_data.game_date_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.DailyWords)
    query = query.filter(and_(models.DailyWords.id == id))
    daily_words_edited_record = query.first()

    if daily_words_edited_record:
        for key, value in {
            "id": id,
            "word": word,
            "game_date_dt": game_date_dt,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(daily_words_edited_record, key, value)

        db.commit()

        db.refresh(daily_words_edited_record)

        daily_words_edited_record = (
            daily_words_edited_record.to_dict()
            if hasattr(daily_words_edited_record, "to_dict")
            else vars(daily_words_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"daily_words_edited_record": daily_words_edited_record},
    }
    return res


async def delete_daily_words_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DailyWords)
    query = query.filter(and_(models.DailyWords.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        daily_words_deleted = record_to_delete.to_dict()
    else:
        daily_words_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"daily_words_deleted": daily_words_deleted},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def delete_games_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Games)
    query = query.filter(and_(models.Games.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        games_deleted = record_to_delete.to_dict()
    else:
        games_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"games_deleted": games_deleted},
    }
    return res


async def get_guesses(
    request: Request,
    db: Session,
):

    query = db.query(models.Guesses)

    guesses_all = query.all()
    guesses_all = (
        [new_data.to_dict() for new_data in guesses_all] if guesses_all else guesses_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guesses_all": guesses_all},
    }
    return res


async def get_guesses_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Guesses)
    query = query.filter(and_(models.Guesses.id == id))

    guesses_one = query.first()

    guesses_one = (
        (
            guesses_one.to_dict()
            if hasattr(guesses_one, "to_dict")
            else vars(guesses_one)
        )
        if guesses_one
        else guesses_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guesses_one": guesses_one},
    }
    return res


async def post_guesses(
    request: Request,
    db: Session,
    raw_data: schemas.PostGuesses,
):
    game_id: Union[int, float] = raw_data.game_id
    guess_word: str = raw_data.guess_word
    attempt_number: Union[int, float] = raw_data.attempt_number
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "game_id": game_id,
        "guess_word": guess_word,
        "created_at_dt": created_at_dt,
        "attempt_number": attempt_number,
    }
    new_guesses = models.Guesses(**record_to_be_added)
    db.add(new_guesses)
    db.commit()
    db.refresh(new_guesses)
    guesses_inserted_record = new_guesses.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guesses_inserted_record": guesses_inserted_record},
    }
    return res


async def put_guesses_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGuessesId,
):
    id: str = raw_data.id
    game_id: Union[int, float] = raw_data.game_id
    guess_word: str = raw_data.guess_word
    attempt_number: Union[int, float] = raw_data.attempt_number
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Guesses)
    query = query.filter(and_(models.Guesses.id == id))
    guesses_edited_record = query.first()

    if guesses_edited_record:
        for key, value in {
            "id": id,
            "game_id": game_id,
            "guess_word": guess_word,
            "created_at_dt": created_at_dt,
            "attempt_number": attempt_number,
        }.items():
            setattr(guesses_edited_record, key, value)

        db.commit()

        db.refresh(guesses_edited_record)

        guesses_edited_record = (
            guesses_edited_record.to_dict()
            if hasattr(guesses_edited_record, "to_dict")
            else vars(guesses_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guesses_edited_record": guesses_edited_record},
    }
    return res


async def get_user_stats(
    request: Request,
    db: Session,
):

    query = db.query(models.UserStats)

    user_stats_all = query.all()
    user_stats_all = (
        [new_data.to_dict() for new_data in user_stats_all]
        if user_stats_all
        else user_stats_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_stats_all": user_stats_all},
    }
    return res


async def get_user_stats_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserStats)
    query = query.filter(and_(models.UserStats.id == id))

    user_stats_one = query.first()

    user_stats_one = (
        (
            user_stats_one.to_dict()
            if hasattr(user_stats_one, "to_dict")
            else vars(user_stats_one)
        )
        if user_stats_one
        else user_stats_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_stats_one": user_stats_one},
    }
    return res


async def post_user_stats(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserStats,
):
    user_id: Union[int, float] = raw_data.user_id
    total_games_won: Union[int, float] = raw_data.total_games_won
    current_win_streak: Union[int, float] = raw_data.current_win_streak
    max_win_streak: Union[int, float] = raw_data.max_win_streak
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "updated_at_dt": updated_at_dt,
        "max_win_streak": max_win_streak,
        "total_games_won": total_games_won,
        "current_win_streak": current_win_streak,
    }
    new_user_stats = models.UserStats(**record_to_be_added)
    db.add(new_user_stats)
    db.commit()
    db.refresh(new_user_stats)
    user_stats_inserted_record = new_user_stats.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_stats_inserted_record": user_stats_inserted_record},
    }
    return res


async def put_user_stats_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserStatsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    total_games_won: Union[int, float] = raw_data.total_games_won
    current_win_streak: Union[int, float] = raw_data.current_win_streak
    max_win_streak: Union[int, float] = raw_data.max_win_streak
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.UserStats)
    query = query.filter(and_(models.UserStats.id == id))
    user_stats_edited_record = query.first()

    if user_stats_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "updated_at_dt": updated_at_dt,
            "max_win_streak": max_win_streak,
            "total_games_won": total_games_won,
            "current_win_streak": current_win_streak,
        }.items():
            setattr(user_stats_edited_record, key, value)

        db.commit()

        db.refresh(user_stats_edited_record)

        user_stats_edited_record = (
            user_stats_edited_record.to_dict()
            if hasattr(user_stats_edited_record, "to_dict")
            else vars(user_stats_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_stats_edited_record": user_stats_edited_record},
    }
    return res


async def delete_guesses_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Guesses)
    query = query.filter(and_(models.Guesses.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        guesses_deleted = record_to_delete.to_dict()
    else:
        guesses_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guesses_deleted": guesses_deleted},
    }
    return res


async def delete_user_stats_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserStats)
    query = query.filter(and_(models.UserStats.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_stats_deleted = record_to_delete.to_dict()
    else:
        user_stats_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_stats_deleted": user_stats_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJrZXNoYXYuc2hhcm1hQG5vdm9zdGFjay5jb20iLCAidXNlcl9pZCI6ICI0NGFjNTA2NmRiODE0ZWZjYmI2ZDJlZDY1ZDRiYjk2OCIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTAxIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICI0NGFjNTA2NmRiODE0ZWZjYmI2ZDJlZDY1ZDRiYjk2OCIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4MzM2NzEzOCwgImV4cGlyeV90aW1lIjogMTc4MzM2NzEzOH1zA-QPA1tO7uak-CUOahMNscNer0L1fQZwKjC0HP7xLjESj1B3LevvJ0WRkxqVg_YezIRUkpHH3ex9fNBBDG0D",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_0601fac5cbdd4c5bb3dada823c603427",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """TpdgGQ4cJgaDFioCYvxXgOPThJI5XF4KOOm58bCsbpY="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """TpdgGQ4cJgaDFioCYvxXgOPThJI5XF4KOOm58bCsbpY=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """TpdgGQ4cJgaDFioCYvxXgOPThJI5XF4KOOm58bCsbpY="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
