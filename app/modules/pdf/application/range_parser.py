import re

from app.core.errors import EmptyRangeInputError, InvalidRangeError
from app.core.models import PageRange

_TOKEN_PATTERN = re.compile(r"^\d+(-\d+)?$")


def parse_ranges(text: str) -> list[PageRange]:
    tokens = [token.strip().replace(" ", "") for token in text.split(",")]
    ranges: list[PageRange] = []

    for position, token in enumerate(tokens, start=1):
        if not token:
            continue
        _validate_token(token, position)
        try:
            ranges.append(_token_to_range(token, position))
        except ValueError as exc:
            raise InvalidRangeError(token, position, str(exc)) from exc

    if not ranges:
        raise EmptyRangeInputError()
    return ranges


def _validate_token(token: str, position: int) -> None:
    if not _TOKEN_PATTERN.fullmatch(token):
        raise InvalidRangeError(token, position)


def _token_to_range(token: str, position: int) -> PageRange:
    if "-" in token:
        start_text, end_text = token.split("-", 1)
        start, end = int(start_text), int(end_text)
        if start > end:
            raise InvalidRangeError(token, position, "el inicio no puede ser mayor que el fin")
        return PageRange(start, end)
    page = int(token)
    return PageRange(page, page)