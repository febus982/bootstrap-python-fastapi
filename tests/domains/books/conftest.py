import pytest
from sqlalchemy_bind_manager.testing import FakeUnitOfWork

from common.storage.SQLAlchemy.unit_of_work import AppUnitOfWork


@pytest.fixture
def fake_uow() -> FakeUnitOfWork[AppUnitOfWork]:
    def _save_book(x):
        x.book_id = 123
        return x

    fake = FakeUnitOfWork(AppUnitOfWork)
    fake.repos.books.save.side_effect = _save_book

    return fake
