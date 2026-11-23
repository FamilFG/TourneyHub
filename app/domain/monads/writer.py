"""Writer monad for audit logging."""

from collections.abc import Callable
from typing import Generic, TypeVar

T = TypeVar("T")
U = TypeVar("U")


class Writer(Generic[T]):
    #accumulates value along with a list of log messages
    def __init__(self, value: T, logs: list[str] | None = None):
        self.value = value
        self.logs = logs if logs is not None else []

    def map(self, func: Callable[[T], U]) -> "Writer[U]":
        return Writer(func(self.value), list(self.logs))

    def bind(self, func: Callable[[T], "Writer[U]"]) -> "Writer[U]":
        next_writer = func(self.value)
        return Writer(next_writer.value, self.logs + next_writer.logs)

    def tell(self, message: str) -> "Writer[T]":
        #appends an audit log entry
        return Writer(self.value, self.logs + [message])
