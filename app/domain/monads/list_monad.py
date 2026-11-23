"""List monad for nondeterministic computations and Cartesian products."""

from collections.abc import Callable
from typing import Generic, TypeVar

T = TypeVar("T")
U = TypeVar("U")


class ListMonad(Generic[T]):
    #wraps a python list providing functional map and bind
    def __init__(self, items: list[T]):
        self.items = items

    def map(self, func: Callable[[T], U]) -> "ListMonad[U]":
        return ListMonad([func(x) for x in self.items])

    def bind(self, func: Callable[[T], "ListMonad[U]"]) -> "ListMonad[U]":
        #flattens the result of applying func across all items
        result: list[U] = []
        for x in self.items:
            result.extend(func(x).items)
        return ListMonad(result)

    def to_list(self) -> list[T]:
        return list(self.items)
