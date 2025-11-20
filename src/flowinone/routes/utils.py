import logging
from contextlib import contextmanager
from typing import Generator, TypedDict

from eagle.errors import EagleError
from eagle.types import Entry
from yarl import URL

logger = logging.getLogger(__name__)


@contextmanager
def catch_eagle_errors() -> Generator[None, None, None]:
    try:
        yield
    except EagleError as e:
        logger.exception(e)
