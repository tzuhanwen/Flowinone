from flask import abort

from flowinone.eagle_api import Eagle, EagleError

from .formatter import format_eagle_items


eg = Eagle()

class EagleImages:

    def get_by_folderid(self, eagle_folder_id: str):
        """
        獲取 Eagle API 提供的指定資料夾內的圖片資訊，符合 EAGLE API 格式
        """

        try:
            response = eg.list_items(folders=[eagle_folder_id], raise_on_error=True)
        except EagleError as e:
            abort(
                500,
                description=f"Failed to fetch images from Eagle folder: {e}",
            )

        # df = eg.get_folders_df()
        # row = df[df["id"] == eagle_folder_id]  ###並沒有recursive地找...
        # if row.empty:
        #     return []
        # folder_name = row.iloc[0]["name"]
        folder_links = []
        current_folder, parent_folder = _get_eagle_folder_context(eagle_folder_id)
        if parent_folder:
            parent_id = parent_folder.get("id")
            parent_name = parent_folder.get("name", parent_id)
            if parent_id:
                folder_links.append(
                    {
                        "id": parent_id,
                        "name": parent_name,
                        "url": f"/EAGLE_folder/{parent_id}/",
                    }
                )

        folder_name = current_folder.get("name") if current_folder else eagle_folder_id

        metadata = {
            "name": folder_name,
            "category": "folder",
            "tags": [],
            "path": f"/EAGLE_folder/{eagle_folder_id}",
            "thumbnail_route": DEFAULT_THUMBNAIL_PATH,
            "filesystem_path": None,
            "folders": folder_links,
        }
        image_items = response.get("data", [])
        data = format_eagle_items(image_items)
        return metadata, data