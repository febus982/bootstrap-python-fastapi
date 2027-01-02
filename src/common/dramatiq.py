import logging

import orjson
from dependency_injector.containers import Container
from dramatiq import Middleware, set_broker, set_encoder
from dramatiq.asyncio import get_event_loop_thread
from dramatiq.broker import Broker
from dramatiq.brokers.redis import RedisBroker
from dramatiq.brokers.stub import StubBroker
from dramatiq.encoder import DecodeError, Encoder, MessageData
from dramatiq.middleware import AsyncIO, MiddlewareError

from .config import AppConfig


class ORJSONEncoder(Encoder):
    """Encodes messages as JSON. orjson is much faster than json."""

    def encode(self, data: MessageData) -> bytes:
        return orjson.dumps(data)

    def decode(self, data: bytes) -> MessageData:
        try:
            return orjson.loads(data)
        except orjson.JSONDecodeError as e:
            raise DecodeError("failed to decode message %r" % (data,), data, e) from None


def init_dramatiq(config: AppConfig):
    broker: Broker

    if config.DRAMATIQ.REDIS_URL is not None:
        broker = RedisBroker(url=config.DRAMATIQ.REDIS_URL)
    else:
        broker = StubBroker()
        # broker.emit_after("process_boot")
        if config.ENVIRONMENT not in ["test", "local"]:
            logging.critical(
                "Running a non-test/non-local environment without Redis URL set",
                extra={"ENVIRONMENT": config.ENVIRONMENT},
            )
    broker.add_middleware(AsyncIO())
    set_broker(broker)
    set_encoder(ORJSONEncoder())


class ContainerResources(Middleware):
    """
    Opens the container resources (database connections, tracing) before the
    worker consumes any message, and closes them after the last one.

    They run on the event loop of the AsyncIO middleware, added before this one
    by `init_dramatiq()`.
    """

    def __init__(self, container: Container) -> None:
        self._container = container

    def before_worker_boot(self, broker, worker):
        try:
            get_event_loop_thread().run_coroutine(self._init_resources())  # type: ignore[union-attr]
        except Exception as error:
            # Dramatiq only logs the other errors of its hooks: the worker would run without its resources
            raise MiddlewareError("Failed to open the container resources") from error

    def after_worker_shutdown(self, broker, worker):
        get_event_loop_thread().run_coroutine(self._shutdown_resources())  # type: ignore[union-attr]

    # The container starts its asynchronous resources on the event loop it is called from
    async def _init_resources(self) -> None:
        await self._container.init_resources()  # type: ignore[misc]

    async def _shutdown_resources(self) -> None:
        await self._container.shutdown_resources()  # type: ignore[misc]
