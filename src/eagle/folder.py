from typing import Any

from flask import abort

from .eagle_api import EagleAPI
from .errors import EagleError


def get_folders(eagle_api: EagleAPI) -> Any:
    """
    獲取 Eagle API 提供的所有資料夾資訊
    """
    lib_info = eagle_api.get_library_info()
        
    
    data = []
    for folder in lib_info.folders:
        
        folder_name = folder.name if folder.name is not None else "Unnamed Folder"

        # 取得 Eagle 資料夾內的縮圖
        image_items = eagle_api.list_items(folders=[folder.id])
        image_items.sort(key=lambda x: x.name)

        if image_items:
            first_image = image_items[0]
            thumbnail_route = f"/serve_image/{lib_info.library.path}/images/{first_image.id}.info/{first_image.name}.{first_image.ext}"
        else:
            DEFAULT_THUMBNAIL_ROUTE

        data.append(
            {
                "name": folder_name,
                "id": folder.id,
                "url": f"/EAGLE_folder/{folder.id}/",
                "thumbnail_route": thumbnail_route,
                "item_path": None,
                "media_type": "folder",
                "ext": None,
            }
        )

    metadata = {
        "name": "All Eagle Folders",
        "category": "collections",
        "tags": ["eagle", "folders"],
        "path": "/EAGLE_folder",
        "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
        "filesystem_path": eagle_api.get_library_info().library.path,
    }

    return metadata, data



def get_eagle_folder_context(folder_id, eagle_api: EagleAPI) -> tuple[|None, |None]:
    """
    取得指定 Eagle 資料夾及其父資料夾資訊。
    Returns (current_folder, parent_folder)
    """
    try:
        response = eagle_api.get_library_info()
    except EagleError as e:
        return None, None

    folders = response.get("folders", [])

    def _search(nodes, parent=None):
        for node in nodes:
            if node.get("id") == folder_id:
                return node, parent
            result = _search(node.get("children", []), node)
            if result is not None:
                return result
        return None

    found = _search(folders)
    if not found:
        return None, None
    return found
