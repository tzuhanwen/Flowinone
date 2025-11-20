from .eagle_api import EagleAPI, SearchPayload
from .eagle_api.types import Id
from .folder import get_folder, get_folders
from .types import Entry, FolderEntry, FetchResult
from .fetcher import get_entries


class Eagle:

    def __init__(self, hostname: str = "localhost", port: int = 41595) -> None:
        self.api = EagleAPI(hostname, port)

    def get_entries(self, payload: SearchPayload | None) -> FetchResult[dict[Id, Entry]]:
        return get_entries(payload, self.api)

    def get_folders(self) -> FetchResult[dict[Id, Entry]]:
        return get_folders(self.api)
    
    # def get_folder_contexts(self, folder_id: Id) -> tuple[Folder, ParentFolder | None] | tuple[None, None]:
    #     return get_folder_contexts(folder_id, self.api)
    
    def get_folder(self, folder_id: Id) -> FetchResult[FolderEntry]:
        return get_folder(folder_id, self.api)
        
    def get_subfolders_info(self, folder_id: Id):
        """
        根據指定的 folder_id，取出其 children（子資料夾 id list），
        並組成符合前端展示格式的 list of dict。
        """

        df = self.api.folders.get_df()

        # 找出指定 folder row
        row = df[df["id"] == folder_id]
        if row.empty:
            return []

        children_infos = row.iloc[0]["children"]  # 是 list
        result = []

        for child_info in children_infos:
            child_id = child_info["id"]
            # child_row = df[df["id"] == child_info["id"]]
            # if child_row.empty:
            # continue

            # child = child_row.iloc[0]
            sub_name = child_info.get("name", f"(unnamed-{child_id})")
            path = f"/EAGLE_folder/{child_id}"

            # 嘗試取一張圖作為縮圖
            thumbnail_route = DEFAULT_THUMBNAIL_ROUTE
            
            items = self.api.list_items(folders=[child_id])
            
            if items:
                first_img = items[0]
                image_id = first_img["id"]
                image_name = first_img["name"]
                image_ext = first_img["ext"]
                base = eagle_api.get_library_info().library.path
                thumbnail_route = (
                    f"/serve_image/{base}/images/{image_id}.info/{image_name}.{image_ext}"
                )

            result.append(
                {
                    "name": f"📁 {sub_name}",
                    "url": path,
                    "thumbnail_route": thumbnail_route,
                    "item_path": None,
                    "media_type": "folder",
                    "ext": None,
                }
            )

        return result
