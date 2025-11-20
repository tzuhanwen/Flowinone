from dataclasses import dataclass
from pathlib import Path
from typing import TypeAlias

from .eagle_api import EagleAPI, SearchPayload
from .eagle_api.types import FolderBase, Folder, Id
from .types import Entry, FetchResult, MediaType, FolderEntry
from .errors import EagleError

# ParentFolder: TypeAlias = Folder


def get_folders(eagle_api: EagleAPI) -> FetchResult[dict[Id, Entry]]:
    """
    獲取 Eagle API 提供的所有資料夾資訊
    """
    lib_info = eagle_api.get_library_info()
    lib_path = lib_info.library.path
        
    folders: dict[Id, Entry] = {}
    for folder in lib_info.folders:
        entry = _build_folder_entry(folder, lib_path, eagle_api)
        folders[folder.id] = entry

    return FetchResult(lib_info.library.path, folders)


def get_folder(folder_id: Id, eagle_api: EagleAPI) -> FetchResult[FolderEntry]:
    
    lib_info = eagle_api.get_library_info()
    lib_path = lib_info.library.path

    folder: Folder | None = None
    for candidate_folder in lib_info.folders:
        if candidate_folder.id != folder_id:
            continue
        folder = candidate_folder
        break
        
    if folder is None:
        raise EagleError(f"no folder with folder_id `{folder_id}`")

    entry = _build_folder_entry(folder, lib_path, eagle_api)

    items = eagle_api.search(SearchPayload(folders=[folder.id]))
    subfolder_entries = {
        subfolder.id: _build_folder_entry(subfolder, lib_path, eagle_api) 
        for subfolder in folder.children
    }

    children = subfolder_entries | {
        item.id: Entry.from_api(item, lib_path) for item in items
    }

    folder_entry =  FolderEntry.from_entry(
        entry,
        children=children
    )

    return FetchResult(
        lib_path,
        folder_entry,
    )

def _build_folder_entry(folder: FolderBase, lib_path: Path, eagle_api: EagleAPI) -> Entry:
    
    items = eagle_api.search(SearchPayload(folders=[folder.id]))

    # TODO: 自選資料夾封面
    # items.sort(key=lambda x: x.name)

    thumbnail_path: Path | None = None
    if items:
        thumbnail_path = Entry.from_api(items[0], lib_path).thumbnail_path

    return Entry(
        name=folder.name,
        id=folder.id,
        thumbnail_path=thumbnail_path,
        media_type=MediaType.FOLDER,
        ext=None
    )


# def get_folder_contexts(
#     folder_id: Id, eagle_api: EagleAPI
# ) -> tuple[Folder, ParentFolder | None] | tuple[None, None]:
#     """
#     取得指定 Eagle 資料夾及其父資料夾資訊。
#     Returns (current_folder, parent_folder)
#     """
#     try:
#         lib_info = eagle_api.get_library_info()
#     except EagleError as e:
#         return None, None

#     return _search_folder(folder_id, lib_info.folders, None)


# def _search_folder(
#     target_folder_id: Id, folders: list[Folder], parent: Folder | None
# ) -> tuple[Folder, ParentFolder | None] | tuple[None, None]:
    
#     for folder in folders:
#         if folder.id == target_folder_id:
#             return folder, parent
#         result = _search_folder(target_folder_id, folder.children, folder)
#         if result[0] is not None:
#             return result
#     return None, None