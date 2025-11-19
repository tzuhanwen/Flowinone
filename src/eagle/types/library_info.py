from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from .commons import Tag, Id

class EntryType(StrEnum):
    FOLDER = "folder"


class FolderBase(BaseModel):
    id: Id
    name: str
    description: str
    children: list
    modification_time: int = Field(alias="modificationTime")
    icon_color: str = Field(alias="iconColor")

class Folder(FolderBase):
    tags: list
    password: str
    passwordTips: str


class SmartFolderRule(BaseModel):
    type: EntryType = Field(alias="property")
    method: str
    value: str
    

class SmartFolderCondition(BaseModel):
    rules: list[SmartFolderRule]
    operation: Literal["OR", "AND"] = Field(alias="match")
    boolean: bool
    hash_key: str = Field(alias="$$hashKey")


class SmartFolder(FolderBase):
    icon: str
    conditions: list[SmartFolderCondition]


class QuickAccess(BaseModel):
    type: EntryType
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
    modification_time: int = Field(alias="modificationTime")
    version: str = Field(alias="applicationVersion")
    library: LibraryBasicInfo
