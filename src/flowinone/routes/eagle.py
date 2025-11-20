import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException
from fastapi.responses import RedirectResponse, FileResponse
from fastapi.templating import Jinja2Templates
from yarl import URL

from eagle import Eagle
from eagle.types import Id, Tag

from ..subapp_orchestrators import EagleApp
from .utils import catch_eagle_errors

logger = logging.getLogger(__name__)

# from file_handler import (
#     get_eagle_folders,
#     get_eagle_images_by_folderid,
#     get_eagle_images_by_tag,
#     get_eagle_tags,
#     get_eagle_image_details,
#     get_eagle_video_details,
#     get_subfolders_info,
#     get_eagle_stream_items,
# )

# from .utils import RouteRegistry

# reg = RouteRegistry()

app = FastAPI()
templates = Jinja2Templates(directory="templates")

eagle = EagleApp(Eagle())


@app.get("/thumbnail")
def serve_thumbnail(thumbnail: str):
    """serve all thumbnails"""
    resolved_path = Path(thumbnail).resolve()
    logger.debug(f"{thumbnail=}, {resolved_path=}")

    # 安全檢查：避免 ../ 路徑逃逸
    if eagle.lib_path not in resolved_path.parents:
        raise HTTPException(403)

    return FileResponse(resolved_path)


@app.route("/collections")
def view_collections(request: Request, src: str = "external"):
    """顯示 DB main 目錄，使用 view_both 版型"""
    metadata, data = get_all_folders_info(src)
    return templates.TemplateResponse(
        request,
        "view_both.html", 
        {"metadata": metadata, "data": data}
    )


@app.get("/folders")
async def list_all_eagle_folder(request: Request):
    """列出所有 Eagle 資料夾，並符合 EAGLE API 樣式"""

    prefix = URL(request.scope["root_path"])

    with catch_eagle_errors():
        metadata, folder_chips = eagle.get_folders(prefix)

        return templates.TemplateResponse(
            request,
            "view_both.html", 
            {
                "metadata": metadata, 
                "data": folder_chips,
            }
        )


@app.get("/folder/{folder_id}")
async def view_eagle_folder(request: Request, folder_id: Id):
    """顯示指定 Eagle 資料夾 ID 下的所有圖片"""

    prefix = URL(request.scope["root_path"])

    with catch_eagle_errors():

        metadata, entries = eagle.get_folder(folder_id, prefix)

        return templates.TemplateResponse(
            request,
            "view_both.html", 
            {"metadata": metadata, "data": entries}
        )



# @app.get("/EAGLE_tags/")
# def list_eagle_tags():
#     """列出 Eagle 中的所有標籤並提供連結"""
#     metadata, tags = get_eagle_tags()
#     return render_template("eagle_tags.html", metadata=metadata, tags=tags)


@app.get("/tag/{target_tag}")
def view_images_by_tag(request: Request, target_tag: Tag):
    """
    顯示所有帶有指定標籤的圖片，並符合 EAGLE API 格式。

    Args:
        target_tag (str): 要查詢的標籤。

    Returns:
        渲染的 HTML 頁面，顯示所有具有該標籤的圖片。
    """
    metadata, images = eagle.get_eagle_images_by_tag(target_tag)

    for image in images:
        if image.media_type == "video":
            image.url = request.url_for(
                "view_eagle_video", item_id=image.id
            )
        elif image.media_type == "image":
            image.url = request.url_for(
                "view_eagle_image", item_id=image.id
            )

    return templates.TemplateResponse(
        request,
        "view_both.html", 
        {"metadata": metadata, "data": images}
    )


# @app.get("/EAGLE_stream/")
# def eagle_stream():
#     """顯示無限滾動串流頁面"""
#     return render_template("eagle_stream.html")


# @app.get("/EAGLE_video/<item_id>/")
# def view_eagle_video(item_id):
#     """顯示 Eagle 影片的詳細資訊與播放器頁面"""
#     metadata, video = get_eagle_video_details(item_id)
#     return_to = request.args.get("return_to")
#     if return_to:
#         video["parent_url"] = return_to
#     else:
#         video["parent_url"] = request.referrer or url_for("index")
#     return render_template("video_player.html", metadata=metadata, video=video)


# @app.get("/EAGLE_image/<item_id>/")
# def view_eagle_image(item_id):
#     """顯示 Eagle 圖片的詳細資訊與展示頁面"""
#     metadata, image = get_eagle_image_details(item_id)
#     return_to = request.args.get("return_to")
#     if return_to:
#         image["parent_url"] = return_to
#     else:
#         image["parent_url"] = request.referrer or url_for("index")
#     return render_template("image_viewer.html", metadata=metadata, image=image)


# @app.get("/api/EAGLE_stream/")
# def eagle_stream_data():
#     """提供 Eagle 串流頁面使用的資料"""
#     try:
#         offset = int(request.args.get("offset", 0))
#         limit = int(request.args.get("limit", 30))
#     except ValueError:
#         abort(400, description="Invalid offset or limit")

#     limit = max(1, min(limit, 60))
#     offset = max(0, offset)

#     data = get_eagle_stream_items(offset=offset, limit=limit)
#     items = []
#     for item in data:
#         item_id = item.get("id")
#         if not item_id:
#             continue
#         if item.get("media_type") == "video":
#             detail_url = url_for("view_eagle_video", item_id=item_id)
#         else:
#             detail_url = url_for("view_eagle_image", item_id=item_id)

#         items.append(
#             {
#                 "id": item_id,
#                 "name": item.get("name"),
#                 "thumbnail_route": item.get("thumbnail_route"),
#                 "detail_url": detail_url,
#                 "media_type": item.get("media_type"),
#                 "ext": item.get("ext"),
#             }
#         )

#     return jsonify({"items": items, "nextOffset": offset + len(items)})
