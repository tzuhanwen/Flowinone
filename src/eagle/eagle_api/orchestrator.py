import logging
from pathlib import Path

from pydantic import ValidationError

from .types import LibraryInfo, Item, Id
from ..errors import EagleValidationError
from .runner import EagleAPIRunner
from .search import search, SearchPayload
from .folder_manager import EagleFolder, EagleFolders
from .image_manager import EagleImage

logger = logging.getLogger(__name__)
            

class EagleAPI:
    def __init__(self, hostname: str = "localhost", port: int = 41595) -> None:
        self.eg = EagleAPIRunner(hostname, port)
        self.folder = EagleFolder(self.eg)
        self.folders = EagleFolders(self.eg)
        self.image = EagleImage(self.eg)

    ##### 雜 #####

    def get_application_info(self):
        """
        獲取 Eagle App 應用資訊。
        """
        return self.eg.request("application/info")

    def get_library_info(self) -> LibraryInfo:
        """
        獲取當前運行的 Eagle 資源庫的詳細信息。
        """
        endpoint = "library/info"
        data = self.eg.request(endpoint, "GET")
        try:
            return LibraryInfo.model_validate(data)
        except ValidationError as e:
            raise EagleValidationError(f"returning invalid data format for endpoint `{endpoint}`") from e

    def get_tags(self):
        """
        獲取 Eagle 庫中所有標籤。
        """
        return self.eg.request("tag/list")

    def get_item_info(self, item_id: Id):
        """
        取得指定項目的詳細資訊。
        """

        response = self.eg.request("item/info", "GET", {"itemId": item_id})
        if response.get("status") == "success":
            return response

        # 某些版本的 API 可能使用 id 參數。
        return self.eg.request("item/info", "GET", {"id": item_id})

    def get_current_library_path(self) -> Path:
        """
        获取当前 Eagle 资源库的路径。
        """
        return self.get_library_info().library.path

    def update_item_tags(self, item_id: Id, tags: list[str]):
        """
        未驗證
        更新指定圖片的標籤。

        Args:
            itemId (str): 圖片的 ID。
            tags (List[str]): 新的標籤列表。

        Returns:
            dict: 包含更新操作結果的字典。
        """
        payload = {"itemId": item_id, "tags": tags}
        return self.eg.request("item/update", "POST", payload)

    def search(self, payload: SearchPayload | None) -> list[Item]:
        return search(self.eg, payload=payload)