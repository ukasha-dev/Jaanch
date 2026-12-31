"""Turn Pydantic errors into short messages for people."""

from pydantic import ValidationError


def describe(exc: ValidationError) -> list[str]:
    return [
        f"{'.'.join(str(p) for p in err['loc']) or '<root>'}: {err['msg']}" for err in exc.errors()
    ]
