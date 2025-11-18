import os
import traceback
from datetime import datetime

import mimetypes
from flask import abort

from ..eagle_api import Eagle, EagleError
from ..base_types import IMAGE_EXTENSIONS, VIDEO_EXTENSIONS
from .file_types import DEFAULT_VIDEO_THUMBNAIL_ROUTE
from .checkers import FileChecker
from .utils import _normalize_slashes, _human_readable_size

eg = Eagle()


def get_eagle_video_details(item_id):
    """
    從 Eagle API 取得單一影片項目的詳細資訊並組合成播放器頁面需要的結構。
    """
    response = eg.get_item_info(item_id)
    if response.get("status") != "success":
        abort(
            500, description=f"Failed to fetch Eagle item info: {response.get('data')}"
        )

    item = response.get("data")
    if not item or isinstance(item, list):
        abort(404, description="Video item not found.")

    raw_ext = item.get("ext") or ""
    ext = raw_ext.lower().lstrip(".")
    file_name = item.get("name") or item_id
    file_name_with_ext = item.get("fileName")

    if not ext and file_name_with_ext:
        _, inferred_ext = os.path.splitext(file_name_with_ext)
        ext = inferred_ext.lower().lstrip(".")

    if ext not in VIDEO_EXTENSIONS:
        abort(404, description="Requested Eagle item is not a video.")

    base_library_path = eg.get_current_library_path()
    item_dir = os.path.join(base_library_path, "images", f"{item_id}.info")

    candidate_files = []
    if file_name:
        candidate_files.append(f"{file_name}.{ext}")
    if file_name_with_ext:
        candidate_files.append(file_name_with_ext)
    candidate_files.append(f"{item_id}.{ext}")

    video_path = None
    for candidate in candidate_files:
        candidate_path = os.path.join(item_dir, candidate)
        if os.path.isfile(candidate_path):
            video_path = candidate_path
            break

    if video_path is None and os.path.isdir(item_dir):
        for entry in os.listdir(item_dir):
            if FileChecker.is_video(entry):
                video_path = os.path.join(item_dir, entry)
                file_name, ext = os.path.splitext(entry)
                ext = ext.lstrip(".").lower()
                break

    if video_path is None:
        abort(404, description="Video file not found on disk.")

    normalized_abs_path = _normalize_slashes(os.path.abspath(video_path))
    relative_path = _normalize_slashes(os.path.relpath(video_path, base_library_path))
    file_size = os.path.getsize(video_path)
    modified_time = datetime.fromtimestamp(os.path.getmtime(video_path))

    stream_route = f"/serve_image/{normalized_abs_path}"

    thumbnail_route = DEFAULT_VIDEO_THUMBNAIL_ROUTE
    if os.path.isdir(item_dir):
        stem = os.path.splitext(os.path.basename(video_path))[0]
        for image_ext in IMAGE_EXTENSIONS:
            candidate_thumb = os.path.join(item_dir, f"{stem}_thumbnail.{image_ext}")
            if os.path.isfile(candidate_thumb):
                thumbnail_route = f"/serve_image/{_normalize_slashes(os.path.abspath(candidate_thumb))}"
                break

    tags = item.get("tags") or []
    tags = _normalize_item_tags(tags)

    original_url = item.get("website") or item.get("url")
    folder_ids = _extract_folder_ids(item.get("folders"))
    fallback_folder = item.get("folderId") or item.get("folder_id")
    if not folder_ids and fallback_folder:
        folder_ids = _extract_folder_ids([fallback_folder])
    folder_links = _build_eagle_folder_links(folder_ids)
    similar_items = _build_eagle_similar_items(item_id, tags, folder_ids)
    resolved_ext = ext or os.path.splitext(video_path)[1].lstrip(".").lower() or None

    metadata = {
        "name": item.get("name") or os.path.basename(video_path),
        "category": "eagle-video",
        "tags": tags,
        "path": f"/EAGLE_video/{item_id}/",
        "thumbnail_route": thumbnail_route,
        "filesystem_path": normalized_abs_path,
        "description": item.get("annotation") or item.get("note"),
        "folders": folder_links,
        "similar": similar_items,
        "ext": resolved_ext,
    }

    video_data = {
        "name": metadata["name"],
        "relative_path": relative_path,
        "source_url": stream_route,
        "original_url": original_url,
        "thumbnail_route": thumbnail_route,
        "mime_type": mimetypes.guess_type(video_path)[0] or "video/mp4",
        "size_bytes": file_size,
        "size_display": _human_readable_size(file_size),
        "modified_time": modified_time.strftime("%Y-%m-%d %H:%M"),
        "parent_url": None,
        "download_url": stream_route,
        "folders": folder_links,
        "ext": resolved_ext,
    }

    return metadata, video_data


def get_eagle_image_details(item_id):
    """
    從 Eagle API 取得單一圖片項目的詳細資訊並組合成展示頁面需要的結構。
    """
    response = eg.get_item_info(item_id)
    if response.get("status") != "success":
        abort(
            500, description=f"Failed to fetch Eagle item info: {response.get('data')}"
        )

    item = response.get("data")
    if not item or isinstance(item, list):
        abort(404, description="Image item not found.")

    raw_ext = item.get("ext") or ""
    ext = raw_ext.lower().lstrip(".")
    file_name = item.get("name") or item_id
    file_name_with_ext = item.get("fileName")

    base_library_path = eg.get_current_library_path()
    item_dir = os.path.join(base_library_path, "images", f"{item_id}.info")

    candidate_files = []
    if file_name_with_ext:
        candidate_files.append(file_name_with_ext)
    if file_name:
        candidate_files.append(f"{file_name}.{ext}" if ext else file_name)
    candidate_files.append(f"{item_id}.{ext}" if ext else item_id)

    image_path = None
    resolved_ext = ext
    for candidate in candidate_files:
        if not candidate:
            continue
        candidate_path = os.path.join(item_dir, candidate)
        if os.path.isfile(candidate_path):
            resolved_ext = os.path.splitext(candidate)[1].lstrip(".").lower()
            if resolved_ext in IMAGE_EXTENSIONS:
                image_path = candidate_path
                break

    if image_path is None and os.path.isdir(item_dir):
        for entry in os.listdir(item_dir):
            entry_ext = os.path.splitext(entry)[1].lstrip(".").lower()
            if entry_ext in IMAGE_EXTENSIONS:
                image_path = os.path.join(item_dir, entry)
                resolved_ext = entry_ext
                break

    if image_path is None:
        abort(404, description="Image file not found on disk.")

    normalized_abs_path = _normalize_slashes(os.path.abspath(image_path))
    relative_path = _normalize_slashes(os.path.relpath(image_path, base_library_path))
    file_size = os.path.getsize(image_path)
    modified_time = datetime.fromtimestamp(os.path.getmtime(image_path))

    stream_route = f"/serve_image/{normalized_abs_path}"

    tags = _normalize_item_tags(item.get("tags"))
    original_url = item.get("website") or item.get("url")
    folder_ids = _extract_folder_ids(item.get("folders"))
    fallback_folder = item.get("folderId") or item.get("folder_id")
    if not folder_ids and fallback_folder:
        folder_ids = _extract_folder_ids([fallback_folder])
    folder_links = _build_eagle_folder_links(folder_ids)
    similar_items = _build_eagle_similar_items(item_id, tags, folder_ids)

    metadata = {
        "name": item.get("name") or os.path.basename(image_path),
        "category": "eagle-image",
        "tags": tags,
        "path": f"/EAGLE_image/{item_id}/",
        "thumbnail_route": stream_route,
        "filesystem_path": normalized_abs_path,
        "description": item.get("annotation") or item.get("note"),
        "folders": folder_links,
        "similar": similar_items,
        "ext": resolved_ext or None,
    }

    image_data = {
        "name": metadata["name"],
        "relative_path": relative_path,
        "source_url": stream_route,
        "original_url": original_url,
        "thumbnail_route": stream_route,
        "mime_type": mimetypes.guess_type(image_path)[0]
        or f"image/{resolved_ext or 'jpeg'}",
        "size_bytes": file_size,
        "size_display": _human_readable_size(file_size),
        "modified_time": modified_time.strftime("%Y-%m-%d %H:%M"),
        "parent_url": None,
        "download_url": stream_route,
        "folders": folder_links,
        "ext": resolved_ext or None,
    }

    return metadata, image_data


def get_eagle_folders():
    """
    獲取 Eagle API 提供的所有資料夾資訊
    """
    try:
        lib_info = eg.get_library_info(raise_on_error=True)
    except Exception as e:
        traceback.print_exc()
        abort(500, description=str(e))

    metadata = {
        "name": "All Eagle Folders",
        "category": "collections",
        "tags": ["eagle", "folders"],
        "path": "/EAGLE_folder",
        "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
        "filesystem_path": eg.get_current_library_path(),
    }

    data = []
    for folder in lib_info.get("data", {}).get("folders", []):
        folder_id = folder.get("id")
        folder_name = folder.get("name", "Unnamed Folder")

        # 取得 Eagle 資料夾內的縮圖
        folder_response = eg.list_items(folders=[folder_id])
        image_items = folder_response.get("data", [])
        image_items.sort(key=lambda x: x.get("name", ""))

        if image_items:
            first_image = image_items[0]
            thumbnail_path = f"/serve_image/{eg.get_current_library_path()}/images/{first_image['id']}.info/{first_image['name']}.{first_image['ext']}"
        else:
            DEFAULT_THUMBNAIL_ROUTE

        data.append(
            {
                "name": folder_name,
                "id": folder_id,
                "url": f"/EAGLE_folder/{folder_id}/",
                "thumbnail_route": thumbnail_path,
                "item_path": None,
                "media_type": "folder",
                "ext": None,
            }
        )

    return metadata, data


def _get_eagle_folder_context(folder_id) -> tuple[|None, |None]:
    """
    取得指定 Eagle 資料夾及其父資料夾資訊。
    Returns (current_folder, parent_folder)
    """
    try:
        response = eg.get_library_info(raise_on_error=True)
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


def get_eagle_images_by_folderid(eagle_folder_id: str):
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
    data = _format_eagle_items(image_items)
    return metadata, data


def get_eagle_images_by_tag(target_tag):
    """
    從 Eagle API 獲取所有帶有指定標籤的圖片，符合 EAGLE API 格式。

    Args:
        target_tag (str): 要查詢的標籤。

    Returns:
        (metadata, data): 以符合 EAGLE API 樣式的 `metadata` 與 `data`
    """
    # 從 Eagle API 獲取帶有該標籤的圖片
    try:
        # TODO: implement raise_on_error on list_items
        items = eg.list_items(tags=[target_tag], orderBy="CREATEDATE")
    except Exception:
        traceback.print_exc()
        abort(500, description=f"Error fetching images with tag `{target_tag}`")

    # 設定 metadata
    metadata = {
        "name": f"Images with Tag: {target_tag}",
        "category": "tag",
        "tags": [target_tag],
        "path": f"/EAGLE_tag/{target_tag}",
        "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
        "filesystem_path": None,
    }

    if items is None:
        items = []
    data = _format_eagle_items(items)
    return metadata, data


def get_eagle_tags():
    """
    從 Eagle API 取得所有標籤資訊，整理給前端使用。
    """
    raw_data = eg.get_tags()

    if isinstance(raw_data, dict):
        tag_entries = raw_data.get("tags") or raw_data.get("data") or []
    else:
        tag_entries = raw_data or []

    tags = []
    for entry in tag_entries:
        if isinstance(entry, dict):
            tag_name = entry.get("name") or entry.get("tag") or entry.get("title")
            count_value = (
                entry.get("count")
                or entry.get("itemCount")
                or entry.get("itemsCount")
                or entry.get("childCount")
            )
        else:
            tag_name = str(entry)
            count_value = None

        if not tag_name:
            continue

        try:
            count = int(count_value) if count_value is not None else None
        except (TypeError, ValueError):
            count = None

        tags.append({"name": tag_name, "count": count})

    tags.sort(key=lambda item: item["name"].lower())

    metadata = {
        "name": "EAGLE Tags",
        "category": "tag-list",
        "tags": [],
        "path": "/EAGLE_tags",
        "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
        "filesystem_path": None,
    }

    return metadata, tags


def search_eagle_items(keyword, limit=120):
    """透過 Eagle API 搜尋關鍵字並回傳格式化後的列表。"""
    response = eg.list_items(keyword=keyword, limit=limit, orderBy="CREATEDATE")
    if response.get("status") != "success":
        abort(500, description=f"Failed to search Eagle items: {response.get('data')}")

    raw_items = response.get("data", [])
    data = _format_eagle_items(raw_items)

    metadata = {
        "name": f"Search Results: {keyword}",
        "category": "search",
        "tags": [keyword],
        "path": f"/search?query={keyword}",
        "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
        "filesystem_path": eg.get_current_library_path(),
    }

    return metadata, data


def get_eagle_stream_items(offset=0, limit=30):
    """
    取得 Eagle 圖片/影片串流用的項目清單。
    """
    try:
        response = eg.list_items(limit=limit, offset=offset, orderBy="CREATEDATE")
    except Exception as exc:
        abort(500, description=f"Failed to fetch Eagle stream items: {exc}")

    if response.get("status") != "success":
        abort(
            500,
            description=f"Failed to fetch Eagle stream items: {response.get('data')}",
        )

    raw_items = response.get("data", []) or []
    return _format_eagle_items(raw_items)
