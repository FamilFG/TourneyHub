"""Maybe monad for optional values."""

from collections.abc import Callable
from typing import Generic, TypeVar

T = TypeVar("T")
U = TypeVar("U")


class Maybe(Generic[T]):
    #base class representing optional value (Some or Nothing)
    def is_some(self) -> bool:
        return isinstance(self, Some)

    def is_nothing(self) -> bool:
        return isinstance(self, Nothing)


class Some(Maybe[T]):
    #contains an existing value
    def __init__(self, value: T):
        self.value = value

    def map(self, func: Callable[[T], U]) -> "Maybe[U]":
        return Some(func(self.value))

    def bind(self, func: Callable[[T], "Maybe[U]"]) -> "Maybe[U]":
        return func(self.value)

    def get_or_else(self, default: T) -> T:
        return self.value


class Nothing(Maybe[T]):
    #represents absence of value
    def map(self, func: Callable[[T], U]) -> "Maybe[U]":
        return Nothing()  # type: ignore[return-value]

    def bind(self, func: Callable[[T], "Maybe[U]"]) -> "Maybe[U]":
        return Nothing()  # type: ignore[return-value]

    def get_or_else(self, default: T) -> T:
        return default
