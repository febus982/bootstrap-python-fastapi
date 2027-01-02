from unittest.mock import MagicMock

from dependency_injector.providers import Object
from sqlalchemy_bind_manager import SQLAlchemyBindManager
from starlette.testclient import TestClient


def test_bind_manager_is_open_while_the_application_runs(testapp, test_di_container):
    manager = MagicMock(spec=SQLAlchemyBindManager)

    with test_di_container.SQLAlchemyBindManager.override(Object(manager)):
        with TestClient(app=testapp):
            manager.__aenter__.assert_awaited_once()
            manager.__aexit__.assert_not_awaited()

    manager.__aexit__.assert_awaited_once()
