from dependency_injector.containers import DeclarativeContainer, WiringConfiguration
from dependency_injector.providers import Callable, Dependency, Factory, List, Resource, Singleton
from sqlalchemy_bind_manager import SQLAlchemyBindManager

from common.config import AppConfig
from common.storage.SQLAlchemy import get_binds_metadata, open_bind_manager
from common.storage.SQLAlchemy.unit_of_work import AppUnitOfWork
from common.telemetry import trace_sqlalchemy_binds
from domains.books._gateway_interfaces import (
    BookEventGatewayInterface,
    BookUnitOfWorkInterface,
)
from gateways.event import NullEventGateway


class Container(DeclarativeContainer):
    """
    Dependency injection container.

    Docs: https://python-dependency-injector.ets-labs.org/
    """

    wiring_config = WiringConfiguration(
        packages=[
            "common",
            "domains",
        ]
    )

    """
    We could use the config provider but it would transform our nice typed
    configuration in a dictionary, therefore we return it as a raw object.
    """
    config = Dependency(instance_of=AppConfig)

    """
    Class mappings

    These are classes we want the container to manage the life cycle for
    (e.g. Singletons), we map them using their class name directly.
    """
    SQLAlchemyBindManager = Singleton(
        SQLAlchemyBindManager,
        config=config.provided.SQLALCHEMY_CONFIG,
        metadata=Callable(get_binds_metadata, config.provided.SQLALCHEMY_CONFIG),
    )

    """
    Resources

    They are opened when the application starts and closed when it stops, by
    `container_lifespan()`. Don't inject them: a class that depends on an
    asynchronous resource receives a Future. Inject the provider they use.
    """
    sqlalchemy_connections = Resource(open_bind_manager, SQLAlchemyBindManager)
    sqlalchemy_tracing = Resource(trace_sqlalchemy_binds, SQLAlchemyBindManager)

    """
    Interface => Class mappings

    We use the interface class name as key so that we can trigger the injection
    using `class.__name__` and avoid using any hardcoded string or constant.

    e.g.
    Mapping
        MyInterface = providers.Factory("http_app.storage.repositories.ConcreteClass")

    Usage
        @inject
        def function(
            service: MyInterface = Provide[MyInterface.__name__],
        )
    """

    # The unit of work holds no session, so it can be shared. Each transaction creates its own.
    BookUnitOfWorkInterface: Singleton[BookUnitOfWorkInterface] = Singleton(
        AppUnitOfWork,
        binds=List(SQLAlchemyBindManager.provided.get_async_bind.call()),
    )
    BookEventGatewayInterface: Factory[BookEventGatewayInterface] = Factory(NullEventGateway)
