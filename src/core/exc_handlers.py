from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.core import exceptions as exc


async def already_exists_handler(
    request: Request, error: exc.AlreadyExistsError
) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(error)})


async def not_found_handler(
    request: Request, error: exc.NotFoundError
) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(error)})


async def domain_validation_error_handler(
    request: Request, error: exc.DomainValidationError
) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(error)})


async def repository_error_handler(
    request: Request, error: exc.RepositoryError
) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


async def hasher_error_handler(
    request: Request, error: exc.HasherError
) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error during data processing."},
    )


async def invalid_credentials_handler(
    request: Request, error: exc.InvalidCredentialsException
) -> JSONResponse:
    return JSONResponse(
        status_code=401,
        content={"detail": "Invalid email or password"},
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(exc.AlreadyExistsError, already_exists_handler)
    app.add_exception_handler(exc.NotFoundError, not_found_handler)
    app.add_exception_handler(
        exc.DomainValidationError, domain_validation_error_handler
    )
    app.add_exception_handler(exc.RepositoryError, repository_error_handler)
    app.add_exception_handler(exc.HasherError, hasher_error_handler)
    app.add_exception_handler(
        exc.InvalidCredentialsException, invalid_credentials_handler
    )
