from pathlib import Path
from typing import cast, Literal, TypeAlias

from pydantic import BaseModel
from yarl import URL

MediaType: TypeAlias = Literal["folder", "image", "bookmark"]

DEFAULT_THUMBNAIL_ROUTE = URL("/static/default_thumbnail.svg")
DEFAULT_VIDEO_THUMBNAIL_ROUTE = URL("/static/default_video_thumbnail.svg")


class YoutubeVideo:

    def __init__(self, url: str) -> None:
        self.yarl = URL(url)

        if self.yarl.host is None:
            raise ValueError("incomplete url")

    @property
    def host(self) -> str:
        return cast(str, self.yarl.host)

    @property
    def id(self) -> str | None:
        host = self.host

        if "youtube.com" in host:
            return self.yarl.query.get("v")

        if "youtu.be" in host:
            return self.yarl.path[1:]

    @property
    def thumbnail_url(self) -> URL | None:
        id_ = self.id
        if id_ is not None:
            return URL(f"https://img.youtube.com/vi/{id_}/hqdefault.jpg")

        return None


class Entry(BaseModel):
    name: str
    thumbnail_path: URL
    url: URL
    item_path: Path
    media_type: MediaType
    ext: str | None


class FolderEntry(Entry):
    media_type: MediaType = "folder"
    ext: str | None = None

    @classmethod
    def from_info(cls, display_name: str, abs_path, rel_path, src):

        return cls(
            name=display_name,
            thumbnail_path=_find_directory_thumbnail(abs_path, src),
            url=_build_folder_url(rel_path, src),
            item_path=os.path.abspath(abs_path),
        )
