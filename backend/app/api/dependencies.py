import uuid
from collections.abc import Generator

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Collection
from app.db.session import get_db


def default_collection(db: Session) -> Collection:
    row = db.scalar(select(Collection).where(Collection.name == "Default"))
    if row is None:
        row = Collection(name="Default")
        db.add(row)
        db.flush()
    return row


def require_collection(
    collection_id: uuid.UUID | None, db: Session
) -> Collection:
    if collection_id is None:
        return default_collection(db)
    collection = db.get(Collection, collection_id)
    if collection is None:
        raise HTTPException(404, "Collection not found")
    return collection


def db_dependency() -> Generator[Session, None, None]:
    yield from get_db()
