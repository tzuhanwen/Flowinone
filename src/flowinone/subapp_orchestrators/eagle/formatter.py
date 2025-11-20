from eagle.types import Entry
from yarl import URL

from ..view_types import MediaChip
from ...base_types import DEFAULT_THUMBNAIL_ROUTE


def get_view_dict(entry: Entry, prefix: URL) -> MediaChip:
    thumbnail_path = entry.thumbnail_path
    if thumbnail_path:
        thumbnail = (prefix / "thumbnail").with_query({"thumbnail": thumbnail_path.as_posix()})
    else:
        thumbnail = DEFAULT_THUMBNAIL_ROUTE

    return MediaChip(
        name = entry.name if entry.name else entry.id,
        media_type = entry.media_type,
        url = prefix / entry.media_type / entry.id,
        thumbnail = thumbnail,
    )