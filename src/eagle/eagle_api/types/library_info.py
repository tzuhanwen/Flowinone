from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from .commons import Tag, Id
from .folder import Folder, SmartFolder


class QuickAccessType(StrEnum):
    FOLDER = "folder"


class QuickAccess(BaseModel):
    type: QuickAccessType
    id: Id


class TagGroup(BaseModel):
    id: Id
    name: str
    tags: list[Tag]


class LibraryBasicInfo(BaseModel):
    path: Path
    name: str


class LibraryInfo(BaseModel):
    folders: list[Folder]
    smart_folders: list[SmartFolder] = Field(alias="smartFolders")
    quick_access: list[QuickAccess] = Field(alias="quickAccess")
    tag_groups: list[TagGroup] = Field(alias="tagsGroups")
    modification_time: float = Field(alias="modificationTime")
    version: str = Field(alias="applicationVersion")
    library: LibraryBasicInfo
