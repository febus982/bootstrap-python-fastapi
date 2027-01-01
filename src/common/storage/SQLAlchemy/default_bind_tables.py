from functools import cache

from sqlalchemy import Column, Integer, String, Table
from sqlalchemy.orm import registry

from domains.books._models import BookModel

mapper_registry = registry()


@cache  # A class can be mapped only once per process
def init_tables() -> None:
    books = Table(
        "books",
        mapper_registry.metadata,
        Column("book_id", Integer, primary_key=True),
        Column("title", String(50)),
        Column("author_name", String(50)),
    )
    mapper_registry.map_imperatively(BookModel, books)
