from enum import StrEnum
from pydantic import BaseModel, Field
from typing import Literal

from .commons import Entry


class FolderBase(Entry):
    children: list["FolderBase"]
    description: str | None = None
    modification_time: float = Field(alias="modificationTime")
    icon_color: str | None = Field(default=None, alias="iconColor")


class Folder(FolderBase):
    tags: list
    password: str
    password_tips: str = Field(alias="passwordTips")


class CriterionTargetType(StrEnum):
    FOLDERS = "folders"
    URL = "url"
    TAGS = "tags"


class SmartFolderRule(BaseModel):
    type: CriterionTargetType = Field(alias="property")
    method: str
    value: str | list[str]
    

class SmartFolderCondition(BaseModel):
    rules: list[SmartFolderRule]
    operation: Literal["OR", "AND"] = Field(alias="match")
    boolean: bool
    hash_key: str = Field(alias="$$hashKey")


class SmartFolder(FolderBase):
    icon: str | None = None
    conditions: list[SmartFolderCondition]
