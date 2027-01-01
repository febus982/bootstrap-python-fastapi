from collections.abc import Iterable
from typing import Dict

from sqlalchemy import MetaData

# Importing the tables maps the models
from . import default_bind_tables

BINDS_METADATA: Dict[str, MetaData] = {
    "default": default_bind_tables.mapper_registry.metadata,
}


def get_binds_metadata(bind_names: Iterable[str]) -> Dict[str, MetaData]:
    """
    Alembic needs the metadata of every bind, so we provide
    an empty one for the binds that have no models.
    """
    return {name: BINDS_METADATA.get(name, MetaData()) for name in bind_names}
