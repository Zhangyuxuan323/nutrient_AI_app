from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from foodtaste_api.config import get_settings


class Base(DeclarativeBase):
    pass


def build_session_factory(database_url: str) -> sessionmaker[Session]:
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    engine = create_engine(database_url, connect_args=connect_args)
    return sessionmaker(engine, expire_on_commit=False)


SessionFactory = build_session_factory(get_settings().database_url)


def get_session() -> Generator[Session, None, None]:
    with SessionFactory() as session:
        yield session
