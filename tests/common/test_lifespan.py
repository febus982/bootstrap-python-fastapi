from unittest.mock import patch

from dependency_injector.providers import Object
from sqlalchemy_bind_manager import SQLAlchemyConfig

from common import AppConfig
from common.bootstrap import container_lifespan
from common.di_container import Container


async def test_engines_are_closed_when_the_application_stops(tmp_path):
    container = Container(
        config=Object(
            AppConfig(
                SQLALCHEMY_CONFIG={
                    "default": SQLAlchemyConfig(
                        engine_url=f"sqlite+aiosqlite:///{tmp_path / 'test.db'}", async_engine=True
                    )
                },
                ENVIRONMENT="test",
            )
        )
    )
    engine = container.SQLAlchemyBindManager().get_async_bind().engine

    async with container_lifespan(container)(None):
        async with engine.connect():
            pass
        pool_in_use = engine.pool
        assert pool_in_use.checkedin() == 1

    # Disposing an engine closes its connections, and replaces the pool
    assert engine.pool is not pool_in_use


async def test_queries_are_traced_while_the_application_runs(tmp_path):
    container = Container(
        config=Object(
            AppConfig(
                SQLALCHEMY_CONFIG={
                    "default": SQLAlchemyConfig(
                        engine_url=f"sqlite+aiosqlite:///{tmp_path / 'test.db'}", async_engine=True
                    )
                },
                ENVIRONMENT="test",
            )
        )
    )
    engine = container.SQLAlchemyBindManager().get_async_bind().engine

    with patch("common.telemetry.SQLAlchemyInstrumentor") as instrumentor:
        async with container_lifespan(container)(None):
            instrumentor.return_value.instrument.assert_called_once_with(
                engines=[engine.sync_engine], tracer_provider=None, raise_exception_on_conflict=True
            )
            instrumentor.return_value.uninstrument.assert_not_called()

        instrumentor.return_value.uninstrument.assert_called_once_with()
