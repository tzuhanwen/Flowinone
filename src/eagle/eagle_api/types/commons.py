from typing import TypeAlias

from pydantic import BaseModel

Tag: TypeAlias = str
Id: TypeAlias = str
Extension: TypeAlias = str


class Entry(BaseModel):
    id: Id
    name: str | None