from dataclasses import dataclass, asdict, field
from enum import StrEnum
from pathlib import Path
from typing import cast, Generic, Self, TypeVar

from ..eagle_api.types import Entry as APIEntry, Item, Id, Extension, Folder
from ..errors import EagleValidationError
from .extensions import ImageType, VideoType

FetchResultType = TypeVar("FetchResultType")


class MediaType(StrEnum):
    FOLDER = "folder"
    IMAGE = "image"
    VIDEO = "video"
    UNKNOWN = "unknown"


@dataclass
class Entry:
    name: str | None
    id: Id
    thumbnail_path: Path | None
    media_type: MediaType
    ext: Extension | None

    @classmethod
    def from_api(cls, entry: APIEntry, lib_path: Path) -> Self:
        media_type = cls._determine_media_type(entry)
        return cls(
            name=entry.name,
            id=entry.id,
            thumbnail_path=cls._get_thumbnail_path(entry, media_type, lib_path),
            media_type=media_type,
            ext=getattr(entry, "ext", None)
        )

    @staticmethod
    def _determine_media_type(entry: APIEntry) -> MediaType:
        if isinstance(entry, Folder):
            return MediaType.FOLDER
        if isinstance(entry, Item):
            ext = entry.ext.lower()
            if ext in VideoType:
                return MediaType.VIDEO
            if ext in ImageType:
                return MediaType.IMAGE
        
        return MediaType.UNKNOWN

    @staticmethod
    def _get_thumbnail_path(entry: APIEntry, media_type: MediaType, lib_path: Path) -> Path | None:

        match media_type:
            case "folder":
                return None
            case "video":
                return lib_path / f"images/{entry.id}.info/{entry.name}_thumbnail.png"
            case "image" | _:
                entry = cast(Item, entry)
                return lib_path / f"images/{entry.id}.info/{entry.name}.{entry.ext}"


@dataclass
class FolderEntry(Entry):
    children: dict[Id, Entry] = field(default_factory=dict)
    media_type: MediaType = MediaType.FOLDER
    ext: Extension | None = None
    
    @classmethod
    def from_entry(cls, entry: Entry, children: dict[Id, Entry]) -> Self:
        if entry.media_type != MediaType.FOLDER:
            raise EagleValidationError(f"input entry is not of type folder: {entry}")

        return cls(**asdict(entry), children=children)
    

@dataclass
class FetchResult(Generic[FetchResultType]):
    lib_path: Path
    result: FetchResultType