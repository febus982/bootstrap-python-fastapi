# Inversion of Control

Imagine the code:

```python
# This is file `dependency.py`
def do_something():
    print("I'm doing something")

# This is file `consumer.py`
from dependency import do_something
do_something()
```

The purpose behind using Inversion of Control is reversing the dependency flow in the
code we write. This means we want to `do_something()` without directly importing the
`dependency` module.

## Clean architecture and IoC

Following the principles from clean architecture, `domains` and its subpackages are not
allowed to directly use packages in higher layers and use inversion of control to use
their functionality. E.g.:

`domains.books` requires a unit of work to access books in the database: it opens the
transactions, and provides the repositories to use inside them. Such functionality is
implemented in the `AppUnitOfWork` class, in `common.storage`, using the
`sqlalchemy_bind_manager` external package.

`domains.books` contains a `BookUnitOfWorkInterface` protocol that defines the expected
functionality and the whole domain logic is implemented depending on it.
There's no reference to the `AppUnitOfWork` concrete class or 
`sqlalchemy_bind_manager` package.

We use [dependency-injector](https://python-dependency-injector.ets-labs.org/) to inject
the concrete class whenever the protocol is expected:

```python
def main():
    Container()
    service = BookService()


# file `books/_gateway_interfaces.py`
class BookRepositoryInterface(Protocol):
    async def save(self, book: BookModel) -> BookModel:
        ...


class ActiveBookUnitOfWorkInterface(Protocol):
    @property
    def books(self) -> BookRepositoryInterface:
        ...


class BookUnitOfWorkInterface(Protocol):
    def transaction(
        self, *, read_only: bool = False
    ) -> AbstractAsyncContextManager[ActiveBookUnitOfWorkInterface]:
        ...


# file `domains/books/_service.py`
from domains.books._gateway_interfaces import BookUnitOfWorkInterface
from dependency_injector.wiring import Provide, inject


class BookService:
    uow: BookUnitOfWorkInterface

    @inject
    def __init__(
            self,
            uow: BookUnitOfWorkInterface = Provide["uow"],
    ) -> None:
        self.uow = uow


# file `bootstrap/di_container.py`
from common.storage.SQLAlchemy.unit_of_work import AppUnitOfWork
from dependency_injector.containers import DeclarativeContainer
from dependency_injector.providers import Singleton


class Container(DeclarativeContainer):
    # Note that dependency-injector package only allows string references
    uow: Singleton[BookUnitOfWorkInterface] = Singleton(
        AppUnitOfWork,
        # Other parameters needed by the class
    )
``` 

/// note | Dependency graph

```mermaid
flowchart TD
    di_decorator["DI decorator"]
    main["main()"]

    subgraph common.di_injection
        Container
    end
    subgraph domain.books
        subgraph service
            BookService
        end
        subgraph _data_access_interfaces
            BookUnitOfWorkInterface
        end
    end
    subgraph common.storage
        AppUnitOfWork
    end
    
    main --> common.di_injection
    main --> service
    service --> _data_access_interfaces
    common.di_injection --> _data_access_interfaces
    common.di_injection --> common.storage
    common.storage -. "implements" .-> _data_access_interfaces
    di_decorator -. "injects dependency" .-> service
    di_decorator -. "gets dependency" .-> common.di_injection
```
///

## Startup and shutdown

Some dependencies must be closed when the application stops, such as the database connections.
The container declares them as
[resources](https://python-dependency-injector.ets-labs.org/providers/resource.html), and the
HTTP and Socket.io applications open and close them using `container_lifespan()` as their ASGI
lifespan:

```python
async def open_bind_manager(manager: SQLAlchemyBindManager) -> AsyncIterator[None]:
    async with manager:
        yield


class Container(DeclarativeContainer):
    SQLAlchemyBindManager = Singleton(SQLAlchemyBindManager, ...)
    sqlalchemy_connections = Resource(open_bind_manager, SQLAlchemyBindManager)
```

`SQLAlchemyBindManager` is still a `Singleton`. If it was an asynchronous resource itself,
every class that depends on it would be injected with a `Future`.

The `sqlalchemy_tracing` resource traces the queries of the bind manager's engines. It can't
be done in `instrument_third_party()` with the other libraries: sqlalchemy-bind-manager
imports `create_async_engine` before an entry point can instrument it.

## Alternate approaches to Dependency Injection

Using a Dependency Injection container is the easier solution because it usually takes
care of checking for circular dependencies and invalid setups, and it provides all sort
of helper functions and decorators. It is possible to achieve Inversion of Control
using different techniques (or by combining them together).

### Use directly the DI Container (Service Locator pattern)

Note that you'll want to pass the container in the class constructor and
not import it directly, otherwise you'll end up being dependent on the
concrete classes because nested imported modules, solving nothing.

/// note | Passing the required dependencies in separate parameters, rather than passing the container will make easier to override them in tests
    
///

```python
# file `domains/books/_service.py`
from dependency_injector.containers import DynamicContainer
from domains.books._gateway_interfaces import BookUnitOfWorkInterface


class BookService:
    uow: BookUnitOfWorkInterface

    def __init__(
            self,
            container: DynamicContainer,
    ) -> None:
        self.uow = container.uow()


# entrypoint
from domains.books._service import BookService
from dependency_injector.providers import Singleton
from common.storage.SQLAlchemy.unit_of_work import AppUnitOfWork


def main():
    container = DynamicContainer()
    # Note that dependency-injector package only allows string references
    container.uow = Singleton(
        AppUnitOfWork,
        # Other parameters needed by the class
    )
    service = BookService(container)
```
/// note | Dependency graph

```mermaid
flowchart TD
    main["main()"]
    container["DynamicContainer"]
    subgraph domain.books
        subgraph service
            BookService
        end
        subgraph _data_access_interfaces
            BookUnitOfWorkInterface
        end
    end
    subgraph common.storage
        AppUnitOfWork
    end
    
    main --> container
    main --> common.storage
    main -. "passes container as parameter" .-> service
    common.storage -. "implements" .-> _data_access_interfaces
    service --> _data_access_interfaces
    service -. "(only for typing)" .-> container
```
///


### Use a factory

A factory helps with keeping in a single place the mapping between
`BookUnitOfWorkInterface` and `AppUnitOfWork` but
**does not** actually implements the Inversion of Control pattern
(see the Dependency graph). We use local imports to:

* Hide the concrete dependencies when importing the factories module.
* Help with avoiding circular imports

/// admonition | Factories orchestration and circular dependencies
    type: warning

When you have multiple factories and their concrete classes depends
on each other, it could become difficult to orchestrate them so that
the life cycle of the concrete classes is handled in the correct order
and we don't end up in circular dependencies.
///

```python
# file `bootstrap/factories.py`
from domains.books._gateway_interfaces import BookUnitOfWorkInterface


def unit_of_work_factory() -> BookUnitOfWorkInterface:
    from common.storage.SQLAlchemy.unit_of_work import AppUnitOfWork
    return AppUnitOfWork()


# file `domains/books/_service.py`
from domains.books._gateway_interfaces import BookUnitOfWorkInterface
from common.factories import unit_of_work_factory


class BookService:
    uow: BookUnitOfWorkInterface

    def __init__(self) -> None:
        self.uow = unit_of_work_factory()
```

/// note | Dependency graph

```mermaid
flowchart TD
    subgraph common.factories
        unit_of_work_factory
    end
    subgraph domain.books
        subgraph service
            BookService
        end
        subgraph _data_access_interfaces
            BookUnitOfWorkInterface
        end
    end
    subgraph common.storage
        AppUnitOfWork
    end
    
    service --> _data_access_interfaces
    service -- "Runtime dependency" --> unit_of_work_factory
    common.factories --> _data_access_interfaces
    unit_of_work_factory --> AppUnitOfWork
    common.storage -. "implements" .-> _data_access_interfaces
```
///

### Other options

You could write a specific decorator to do dependency injection only for a single parameter.

/// admonition | Additional complexity
    type: warning

At this point the task is becoming more and more complex and we retain the runtime
dependency issue of the factory approach, plus introducing complexities like
identifying the parameter name.

We would need to implement the functionalities a dependency injection container already provides.
///

```python
# file `bootstrap/injectors.py` (Theoretical)
def inject_unit_of_work(f):
    @functools.wraps(f)
    def wrapper(*args, **kwds):
        # This allows overriding the decorator
        if "uow" not in kwds.keys():
            from common.storage.SQLAlchemy.unit_of_work import AppUnitOfWork
            kwds["uow"] = AppUnitOfWork()
        elif not isinstance(kwds["uow"], BookUnitOfWorkInterface):
            import warnings
            warnings.warn(
                f"The specified object ({type(kwds['uow'])})"
                f" is not an instance of BookUnitOfWorkInterface"
            )
        return f(*args, **kwds)

    return wrapper
```
