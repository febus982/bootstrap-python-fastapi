from sqlalchemy import inspect
from sqlalchemy_bind_manager import SQLAlchemyBindManager, SQLAlchemyConfig

from common.storage.SQLAlchemy import BINDS_METADATA, get_binds_metadata
from domains.books._models import BookModel


def test_models_are_mapped_on_the_metadata_of_their_bind():
    assert inspect(BookModel).local_table is BINDS_METADATA["default"].tables["books"]


def test_each_configured_bind_has_metadata():
    config = {
        name: SQLAlchemyConfig(engine_url="sqlite+aiosqlite://", async_engine=True)
        for name in ("default", "without_models")
    }
    sa_manager = SQLAlchemyBindManager(config=config, metadata=get_binds_metadata(config))

    metadata = sa_manager.get_bind_mappers_metadata()

    assert metadata["default"] is BINDS_METADATA["default"]
    assert not metadata["without_models"].tables
