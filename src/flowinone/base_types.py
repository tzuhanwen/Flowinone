from typing import Any, TypeAlias

from yarl import URL

# response.data from a http request
ResponseData: TypeAlias = Any


DEFAULT_THUMBNAIL_ROUTE = URL("/static/default_thumbnail.svg")
DEFAULT_VIDEO_THUMBNAIL_ROUTE = URL("/static/default_video_thumbnail.svg")