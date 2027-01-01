from collections.abc import AsyncIterator

import pytest
from sqlalchemy_bind_manager import SQLAlchemyBindManager, SQLAlchemyConfig

from common.storage.SQLAlchemy import BINDS_METADATA, init_tables


@pytest.fixture(scope="function")
async def test_sa_manager() -> AsyncIterator[SQLAlchemyBindManager]:
    db_config = SQLAlchemyConfig(
        engine_url="sqlite+aiosqlite://",
        engine_options=dict(connect_args={"check_same_thread": False}),
        async_engine=True,
    )
    async with SQLAlchemyBindManager(config=db_config, metadata=BINDS_METADATA) as sa_manager:
        init_tables(sqlalchemy_manager=sa_manager)
        async with sa_manager.get_async_bind().engine.begin() as conn:
            await conn.run_sync(BINDS_METADATA["default"].create_all)

        yield sa_manager
