from dataclasses import dataclass
from pathlib import Path

from .eagle_api import EagleAPI, SearchPayload
from .types import Entry, FetchResult, Id


def get_entries(payload: SearchPayload | None, eagle_api: EagleAPI, lib_path: Path | None = None) -> FetchResult[dict[Id, Entry]]:
    
    if lib_path is None:
        lib_path = eagle_api.get_library_info().library.path

    items = eagle_api.search(payload)

    entries = {item.id: Entry.from_api(item, lib_path) for item in items}
    return FetchResult(
        lib_path,
        entries
    )
