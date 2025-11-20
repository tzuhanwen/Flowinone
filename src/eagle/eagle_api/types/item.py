from pydantic import BaseModel, Field, field_validator

from yarl import URL

from .commons import Tag, Id, Extension, Entry


class Palette(BaseModel):
    color: tuple[int, int, int]
    ratio: float


class Item(Entry):
    size: int
    btime: int
    mtime: int
    ext: Extension
    tags: list[Tag]
    folders: list[Id]
    is_deleted: bool = Field(alias="isDeleted")
    url: URL
    annotation: str | None = None
    modification_time: float = Field(alias="modificationTime")
    height: int | None = None
    width: int | None = None
    palettes: list[Palette] | None = None

    model_config = {"arbitrary_types_allowed": True}

    @field_validator("url", mode="before")
    def convert_to_url(cls, v):
        if isinstance(v, URL):
            return v
        return URL(v)