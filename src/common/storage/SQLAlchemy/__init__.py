from typing import Callable, Dict

from dependency_injector.wiring import Provide, inject
from sqlalchemy import MetaData
from sqlalchemy_bind_manager import SQLAlchemyBindManager

from . import default_bind_tables

# Alembic reads the tables of each bind from here
BINDS_METADATA: Dict[str, MetaData] = {
    "default": default_bind_tables.mapper_registry.metadata,
}

TABLE_INIT_REGISTRY: Dict[str, Callable] = {
    "default": default_bind_tables.init_tables,
}


def init_sqlalchemy():
    init_tables()


@inject
def init_tables(
    sqlalchemy_manager: SQLAlchemyBindManager = Provide[SQLAlchemyBindManager.__name__],
):
    for name in sqlalchemy_manager.get_binds():
        init_function = TABLE_INIT_REGISTRY.get(name)
        if init_function:
            init_function()
