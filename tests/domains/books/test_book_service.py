from unittest.mock import MagicMock, patch

from domains.books import _service, dto
from domains.books._gateway_interfaces import BookEventGatewayInterface
from domains.books._models import BookModel
from domains.books._tasks import book_cpu_intensive_task


async def test_create_book(fake_uow):
    event_gateway = MagicMock(spec=BookEventGatewayInterface)
    book_service = _service.BookService(
        uow=fake_uow.uow,
        event_gateway=event_gateway,
    )
    book = dto.Book(
        title="test",
        author_name="other",
    )
    mocked_task_return = MagicMock
    mocked_task_return.get = MagicMock(return_value=book_cpu_intensive_task(book))
    with patch.object(book_cpu_intensive_task, "send", return_value=mocked_task_return):
        returned_book = await book_service.create_book(book)
    assert book.title == returned_book.title
    assert book.author_name == returned_book.author_name
    assert returned_book.book_id is not None
    event_gateway.emit.assert_called_once()
    fake_uow.repos.books.save.assert_called_once()
    assert fake_uow.commits == 1


async def test_list_books(fake_uow):
    event_gateway = MagicMock(spec=BookEventGatewayInterface)
    book_service = _service.BookService(
        uow=fake_uow.uow,
        event_gateway=event_gateway,
    )
    book = BookModel(
        book_id=2,
        title="test",
        author_name="other",
    )

    fake_uow.repos.books.find.return_value = [book]

    returned_books = await book_service.list_books()
    assert [dto.Book.model_validate(book, from_attributes=True)] == returned_books
    fake_uow.repos.books.find.assert_called_once()
    # A read-only transaction ends with a rollback
    assert (fake_uow.commits, fake_uow.rollbacks) == (0, 1)
