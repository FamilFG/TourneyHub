"""Domain-level custom exceptions."""


class DomainError(Exception):
    #base class for any error happening inside our business rules
    pass


class ValidationError(DomainError):
    #raised when something fails validation (e.g. less than 2 teams)
    pass


class InvalidStateTransitionError(DomainError):
    #raised when an illegal status change is attempted
    pass


class DrawNotAllowedError(DomainError):
    #raised when somebody tries to submit a draw in an elimination match
    pass


class MatchAlreadyCompletedError(DomainError):
    #raised when trying to overwrite a match that already has a final score
    pass
