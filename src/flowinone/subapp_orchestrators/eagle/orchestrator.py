from dataclasses import asdict
from typing import Iterable

from yarl import URL

from eagle import Eagle, SearchPayload
from eagle.types import Id, Entry, FetchResult

from ...base_types import DEFAULT_THUMBNAIL_ROUTE
from ..view_types import FolderMetadata, MediaChip
from .formatter import get_view_dict


class EagleApp:

    def __init__(self, eagle: Eagle) -> None:
        self.eagle = eagle
        self.lib_path = eagle.api.get_library_info().library.path

    def get_folders(self, prefix: URL) -> tuple[FolderMetadata, Iterable[MediaChip]]:
        
        fetch_result = self.eagle.get_folders()
        folders = fetch_result.result.values()
        chips = [get_view_dict(folder, prefix) for folder in folders]
        
        metadata = FolderMetadata(
            name = "All Eagle Folders",
            category = "collections",
            tags = ["eagle", "folders"],
            path = "/folder",
            filesystem_path = fetch_result.lib_path,
        )
        return metadata, chips
    
    def get_folder(self, folder_id: Id, prefix: URL) -> tuple[FolderMetadata, Iterable[MediaChip]]:
        fetch_result = self.eagle.get_folder(folder_id)
        folder = fetch_result.result
        chips = [get_view_dict(child, prefix) for child in folder.children.values()]

        metadata = {
            "name": getattr(folder, "name", folder.id),
            "category": "folder",
            "tags": [],
            # "path": f"/EAGLE_folder/{folder_id}",
            # "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
            # "filesystem_path": None,
            # "folders": folder_links
        }

        return metadata, chips

    def get_images_by_folderid(self, folder_id: Id) -> tuple[FolderMetadata, list[Entry]]:
        """
        獲取 Eagle API 提供的指定資料夾內的圖片資訊
        """
        
        # TODO
        # df = EG.EAGLE_get_folders_df()
        # row = df[df["id"] == eagle_folder_id]  ###並沒有recursive地找...
        # if row.empty:
        #     return []
        # folder_name = row.iloc[0]["name"]
        folder_links = []
        current_folder, parent_folder = self.eagle.get_folder_contexts(folder_id)
        if parent_folder:
            parent_id = parent_folder.id
            parent_name = parent_folder.name or parent_id
            if parent_id:
                folder_links.append({
                    "id": parent_id,
                    "name": parent_name,
                    "url": f"/EAGLE_folder/{parent_id}/"
                })

        folder_name = current_folder.name if current_folder else folder_id

        metadata = {
            "name": folder_name,
            "category": "folder",
            "tags": [],
            "path": f"/EAGLE_folder/{folder_id}",
            "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
            "filesystem_path": None,
            "folders": folder_links
        }
        
        images = [
            child for _id, child in self.eagle.get_folder(folder_id).children.items()
            if child.media_type == "image"
        ]

        return metadata, images
    
    
    def get_eagle_stream_items(self, offset=0, limit=30) -> FetchResult[dict[Id, Entry]]:
        """
        取得 Eagle 圖片/影片串流用的項目清單。
        """
        search_payload = SearchPayload(offset=offset, limit=limit, order_by="CREATEDATE")
        return self.eagle.get_entries(search_payload)


    

    def get_eagle_images_by_tag(self, target_tag) -> tuple[FolderMetadata, list[Entry]]:
        """
        從 Eagle API 獲取所有帶有指定標籤的圖片，符合 EAGLE API 格式。

        Args:
            target_tag (str): 要查詢的標籤。

        Returns:
            (metadata, data): 以符合 EAGLE API 樣式的 `metadata` 與 `data`
        """
        # 從 Eagle API 獲取帶有該標籤的圖片
        search_payload = SearchPayload(tags=[target_tag], order_by="CREATEDATE")
        fetch_result = self.eagle.get_entries(search_payload)

        images = [
            child for _id, child in fetch_result.entries.items()
            if child.media_type == "image"
        ]

        # 設定 metadata
        metadata = {
            "name": f"Images with Tag: {target_tag}",
            "category": "tag",
            "tags": [target_tag],
            "path": f"/EAGLE_tag/{target_tag}",
            "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
            "filesystem_path": None,
        }

        return metadata, images
