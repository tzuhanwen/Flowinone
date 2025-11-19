import logging
from typing import Literal, overload, TypeAlias

import httpx
from httpx import Response
from yarl import URL

from flowinone.base_types import ResponseData
from ..errors import EagleAPIError

HTTPMethod: TypeAlias = Literal["GET", "POST"]

logger = logging.getLogger(__name__)


class EagleAPIRunner:
    def __init__(self, hostname: str = "localhost", port: int = 41595) -> None:
        self.hostname = hostname
        self.port = port
        self.url = URL.build(scheme="http", host=self.hostname, port=self.port) / "api"

    @overload
    def request(
        self,
        endpoint: str,
        method: HTTPMethod = "GET",
        payload: dict | None = None,
        raise_on_error: Literal[True] = True,
    ) -> ResponseData: ...
    @overload
    def request(
        self,
        endpoint: str,
        method: HTTPMethod = "GET",
        payload: dict | None = None,
        raise_on_error: Literal[False]  = False,
    ) -> ResponseData | None: ...
    def request(
        self,
        endpoint: str,
        method: HTTPMethod = "GET",
        payload: dict | None = None,
        raise_on_error: bool = True
    ) -> ResponseData | None:

        try:
            return self._send_request(endpoint, method, payload)
        except httpx.HTTPError as e:
            message = f"Failed to fetch from Eagle, endpoint: {endpoint}"
            if raise_on_error:
                raise EagleAPIError(message) from e
            else:
                logger.exception(message)
                return None
            

    def _send_request(
        self,
        route: str,
        method: Literal["GET", "POST"] = "GET",
        payload: dict | None = None,
    ) -> ResponseData:
        endpoint = str(self.url / route)

        response: Response
        if method == "GET":
            response = httpx.get(endpoint, params=payload)
        elif method == "POST":
            response = httpx.post(endpoint, json=payload)
        
        response.raise_for_status()

        data = response.json().get("data")
        return data
