from dataclasses import dataclass, field, asdict
from typing import Literal

from pydantic import TypeAdapter

from .runner import EagleAPIRunner
from .types import Extension, Tag, Id, Item


@dataclass
class SearchPayload:
    limit: int = 200                                 #  返回的最大項目數量
    offset: int = 0                                  # 偏移量，用於分頁
    order_by: Literal["CREATEDATE", "FILESIZE", "NAME", "RESOLUTION"] = "CREATEDATE"  # 排序方式
    keyword: str | None = None                       # 按關鍵字過濾
    ext: Extension | None = None                     # 按文件擴展名過濾，如 jpg, png
    tags: list[Tag] = field(default_factory=list)    # 按標籤過濾，列表中的標籤以逗號分隔
    folders: list[Id] = field(default_factory=list)  # 按資料夾過濾，資料夾 ID 列表以逗號分隔
    reverse: bool = False                            # (reverse目前無法使用，API有bug)

    def to_payload(self) -> dict[str, str]:
        return {k: v for k, v in asdict(self).items() if v is not None}


def search(
    runner: EagleAPIRunner, 
    payload: SearchPayload | None = None,
    raise_on_error: bool = False,
) -> list[Item]:
    """
    重要的搜尋功能
    使用 /api/item/list 獲取圖片列表。
    """

    if payload is None:
        payload = SearchPayload()

    ### 目前reverse功能壞掉
    # # 构建排序参数，添加 "-" 表示降序
    # if orderBy and reverse:
    #     print('reverse true----------')
    #     orderBy = f"-{orderBy}"

    # 使用通用请求函数
    data = runner.request(
        "item/list", "GET", payload.to_payload(), raise_on_error=raise_on_error
    )

    return TypeAdapter(list[Item]).validate_python(data)

# #### 之後再做
# def add_items_from_path(self, filePaths: list[str], folderId: str):
#     """
#     批量將本地文件導入到指定資料夾。

#     Args:
#         filePaths (List[str]): 文件的絕對路徑列表。
#         folderId (str): 資料夾的 ID。

#     Returns:
#         dict: 包含導入操作結果的字典。
#     """

#     payload = {"paths": filePaths, "folderId": folderId}
#     data = self.eg.request(
#         'http://localhost:41595/api/item/addFromPath', "POST", payload
#     )

#     if data is None:
#         raise ValueError("Failed to add items from path.")
