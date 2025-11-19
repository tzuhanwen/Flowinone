import os

from flowinone.base_types import VIDEO_EXTENSIONS
from eagle.eagle_api import eagle_api


def format_eagle_items(image_items):
    """
    將 Eagle 圖片清單格式化成 EAGLE API 樣式的 data list。
    """
    image_items.sort(key=lambda x: x.get("name", ""))  # 按名稱排序
    data = []

    base = eagle_api.get_current_library_path()
    for image in image_items:
        image_id = image.get("id")
        image_name = image.get("name", "unknown")
        image_ext = image.get("ext", "jpg")
        image_path = (
            f"/serve_image/{base}/images/{image_id}.info/{image_name}.{image_ext}"
        )

        # 特別處理影片縮圖
        normalized_ext = (image_ext or "").lower()
        is_video = normalized_ext in VIDEO_EXTENSIONS
        if normalized_ext == "mp4":
            thumbnail_route = (
                f"/serve_image/{base}/images/{image_id}.info/{image_name}_thumbnail.png"
            )
        else:
            thumbnail_route = image_path

        data.append(
            {
                "id": image_id,
                "name": image_name,
                "url": image_path,
                "thumbnail_route": thumbnail_route,
                "item_path": os.path.abspath(
                    os.path.join(
                        base, "images", f"{image_id}.info", f"{image_name}.{image_ext}"
                    )
                ),
                "media_type": "video" if is_video else "image",
                "ext": normalized_ext or None,
            }
        )

    return data
