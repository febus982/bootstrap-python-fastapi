from sqlalchemy_bind_manager.uow import AsyncUnitOfWork, async_repository

from domains.books._models import BookModel


# The models must be mapped before this class is defined: importing this package does it
class AppUnitOfWork(AsyncUnitOfWork):
    """All the repositories of the application that use the `default` bind."""

    books = async_repository(BookModel)
