from dataclasses import dataclass, field
from pathlib import Path

from eagle.types import Entry
from yarl import URL


@dataclass
class FolderMetadata:
    name: str
    category: str
    description: str | None = None
    filesystem_path: Path | None = None
    path: str | None = None
    thumbnail_route: URL | None = None
    tags: list[str] = field(default_factory=list)
    folders: list[Entry] = field(default_factory=list)
    similar: list["FolderMetadata"] = field(default_factory=list)
    

@dataclass
class MediaChip:
    name: str
    media_type: str
    url: URL
    thumbnail: URL
