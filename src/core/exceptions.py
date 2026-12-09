class AppError(Exception):
    """Base application exception."""


class DomainError(AppError):
    """Base domain exception."""


class NotFoundError(DomainError):
    def __init__(self, entity: str, entity_id: int | str):
        super().__init__(f"{entity} with id '{entity_id}' not found.")
        self.entity = entity
        self.entity_id = entity_id


class AlreadyExistsError(DomainError):
    pass


class InvalidCredentialsException(DomainError):
    pass


class DomainValidationError(DomainError):
    pass


class InfrastructureError(AppError):
    """Base infrastructure exception."""


class RepositoryError(InfrastructureError):
    pass


class HasherError(InfrastructureError):
    pass
