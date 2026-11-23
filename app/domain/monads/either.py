"""Either monad for functional error handling."""

from collections.abc import Callable
from typing import Generic, TypeVar

L = TypeVar("L")
R = TypeVar("R")
T = TypeVar("T")


class Either(Generic[L, R]):
    #base class representing a value of one of two possible types (Left or Right)
    def is_right(self) -> bool:
        return isinstance(self, Right)

    def is_left(self) -> bool:
        return isinstance(self, Left)


class Left(Either[L, R]):
    #represents failure or error case
    def __init__(self, value: L):
        self.value = value

    def map(self, func: Callable[[R], T]) -> "Either[L, T]":
        #left remains unchanged
        return self  # type: ignore[return-value]

    def bind(self, func: Callable[[R], "Either[L, T]"]) -> "Either[L, T]":
        #left remains unchanged
        return self  # type: ignore[return-value]


class Right(Either[L, R]):
    #represents success case containing the value
    def __init__(self, value: R):
        self.value = value

    def map(self, func: Callable[[R], T]) -> "Either[L, T]":
        #apply function to contained value
        return Right(func(self.value))

    def bind(self, func: Callable[[R], "Either[L, T]"]) -> "Either[L, T]":
        #chain another function returning an Either
        return func(self.value)
