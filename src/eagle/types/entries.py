from pydantic import BaseModel, Field

from yarl import URL

from .commons import Tag, Id
from .extensions import Extension


class Palette(BaseModel):
    color: tuple[int, int, int]
    ratio: float


class Item(BaseModel):
    id: Id
    name: str
    size: int
    btime: int
    mtime: int
    ext: Extension
    tags: list[Tag]
    folders: list[Id]
    is_deleted: bool = Field(alias="isDeleted")
    url: URL
    annotation: str
    modification_time: int = Field(alias="modificationTime")
    height: int
    width: int
    palettes: list[Palette]