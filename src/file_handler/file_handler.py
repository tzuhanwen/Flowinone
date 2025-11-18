import json
import os
import random
from collections import OrderedDict
from datetime import datetime
from urllib.parse import quote

import mimetypes
from flask import abort
from config import DB_route_internal, DB_route_external, CHROME_BOOKMARK_PATH

from ..base_types import VIDEO_EXTENSIONS
from ..eagle_api import Eagle
from .checkers import FileChecker
from .file_types import DEFAULT_THUMBNAIL_PATH, YoutubeVideo, Entry
from .utils import _normalize_slashes, _normalize_source, _human_readable_size

eg = Eagle()


def _build_file_route(abs_path, src):
    normalized = _normalize_slashes(abs_path)
    if src == "external":
        return f"/serve_image/{normalized}"
    return f"/{normalized}"


def _build_image_url(rel_path, src):
    normalized_src = _normalize_source(src)
    normalized_path = _normalize_slashes(rel_path or "")
    quoted_path = quote(normalized_path, safe="/")
    query = "?src=external" if normalized_src == "external" else "?src=internal"
    if quoted_path:
        return f"/image/{quoted_path}{query}"
    return f"/image/{query}"


def _build_folder_url(rel_path, src):
    normalized_src = _normalize_source(src)
    normalized_path = _normalize_slashes(rel_path or "")
    quoted_path = quote(normalized_path, safe="/")

    if normalized_src == "external":
        return f"/both/{quoted_path}" if quoted_path else "/"

    if quoted_path:
        return f"/both/{quoted_path}/?src=internal"
    return "/?src=internal"


def _build_video_url(rel_path, src):
    normalized = _normalize_slashes(rel_path)
    quoted_path = quote(normalized, safe="/")
    query = "?src=external" if _normalize_source(src) == "external" else "?src=internal"
    return f"/video/{quoted_path}{query}"


def _safe_relative_path(path):
    if not path:
        return ""
    normalized = _normalize_slashes(os.path.normpath(path))
    if normalized.startswith("../") or normalized == "..":
        abort(403)
    if os.path.isabs(path):
        abort(403)
    return normalized


def get_all_folders_info(src):
    """
    取得 DB_route 內的所有子資料夾資訊，符合 EAGLE API 格式
    src: internal or external
    """

    normalized_src = _normalize_source(src)
    base_dir = DB_route_external if normalized_src == "external" else DB_route_internal

    if not os.path.isdir(base_dir):
        abort(404)

    metadata = {
        "name": "All Collections",
        "category": "collections",
        "tags": ["collection", "group", "Main"],
        "path": "/" if normalized_src == "external" else "/?src=internal",
        "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
        "filesystem_path": os.path.abspath(base_dir),
    }

    data = _collect_directory_entries(base_dir, "", normalized_src)
    return metadata, data


def get_folder_images(folder_path, src=None):
    """
    取得指定資料夾內的所有圖片，符合 EAGLE API 格式
    從任意資料夾（base_dir + folder_path）中取得圖片
    """

    normalized_src = _normalize_source(src)
    safe_folder_path = _safe_relative_path(folder_path)
    base_dir = DB_route_external if normalized_src == "external" else DB_route_internal

    target_dir = (
        os.path.join(base_dir, safe_folder_path) if safe_folder_path else base_dir
    )
    if not os.path.isdir(target_dir):
        abort(404)

    metadata = {
        "name": (
            os.path.basename(safe_folder_path.rstrip("/"))
            if safe_folder_path
            else os.path.basename(os.path.normpath(base_dir))
        ),
        "category": "folder",
        "tags": [],
        "path": _build_folder_url(safe_folder_path, normalized_src),
        "thumbnail_route": _find_directory_thumbnail(target_dir, normalized_src),
        "filesystem_path": os.path.abspath(target_dir),
    }

    data = _collect_directory_entries(base_dir, safe_folder_path, normalized_src)
    return metadata, data


def get_video_details(video_path, src=None):
    """
    取得影片詳細資訊與播放所需路徑。
    """
    normalized_src = _normalize_source(src)
    safe_video_path = _safe_relative_path(video_path)
    base_dir = DB_route_external if normalized_src == "external" else DB_route_internal
    target_path = (
        os.path.join(base_dir, safe_video_path) if safe_video_path else base_dir
    )

    if not os.path.isfile(target_path) or not FileChecker.is_video(target_path):
        abort(404)

    file_name = (
        os.path.basename(safe_video_path)
        if safe_video_path
        else os.path.basename(target_path)
    )
    file_ext = os.path.splitext(file_name)[1].lstrip(".").lower()
    file_size = os.path.getsize(target_path)
    modified_time = datetime.fromtimestamp(os.path.getmtime(target_path))
    thumbnail_route = _find_video_thumbnail(target_path, normalized_src)
    source_url = _build_file_route(target_path, normalized_src)
    mime_type = mimetypes.guess_type(file_name)[0] or "video/mp4"

    parent_relative = _normalize_slashes(os.path.dirname(safe_video_path))
    parent_url = (
        _build_folder_url(parent_relative, normalized_src)
        if parent_relative
        else ("/" if normalized_src == "external" else "/?src=internal")
    )

    folder_links = []
    if parent_relative:
        folder_links.append(
            {
                "name": os.path.basename(parent_relative) or parent_relative,
                "url": parent_url,
            }
        )
    else:
        root_name = (
            os.path.basename(
                os.path.normpath(
                    DB_route_external
                    if normalized_src == "external"
                    else DB_route_internal
                )
            )
            or "Root"
        )
        folder_links.append({"name": root_name, "url": parent_url})

    similar_items = _build_local_similar_items(
        target_path, base_dir, normalized_src, limit=6
    )

    metadata = {
        "name": file_name,
        "category": "video",
        "tags": [],
        "path": _build_video_url(safe_video_path, normalized_src),
        "thumbnail_route": thumbnail_route,
        "filesystem_path": os.path.abspath(os.path.dirname(target_path)),
        "folders": folder_links,
        "similar": similar_items,
        "ext": file_ext or None,
    }

    video_data = {
        "name": file_name,
        "relative_path": safe_video_path,
        "source_url": source_url,
        "thumbnail_route": thumbnail_route,
        "original_url": None,
        "mime_type": mime_type,
        "size_bytes": file_size,
        "size_display": _human_readable_size(file_size),
        "modified_time": modified_time.strftime("%Y-%m-%d %H:%M"),
        "parent_url": parent_url,
        "download_url": source_url,
        "folders": folder_links,
        "ext": file_ext or None,
    }

    return metadata, video_data


def get_image_details(image_path, src=None):
    """
    取得圖片詳細資訊與展示所需路徑。
    """
    normalized_src = _normalize_source(src)
    safe_image_path = _safe_relative_path(image_path)
    base_dir = DB_route_external if normalized_src == "external" else DB_route_internal
    target_path = (
        os.path.join(base_dir, safe_image_path) if safe_image_path else base_dir
    )

    if not os.path.isfile(target_path) or not FileChecker.is_image(target_path):
        abort(404)

    file_name = (
        os.path.basename(safe_image_path)
        if safe_image_path
        else os.path.basename(target_path)
    )
    file_ext = os.path.splitext(file_name)[1].lstrip(".").lower()
    file_size = os.path.getsize(target_path)
    modified_time = datetime.fromtimestamp(os.path.getmtime(target_path))
    source_url = _build_file_route(target_path, normalized_src)
    mime_type = mimetypes.guess_type(file_name)[0] or "image/jpeg"

    parent_relative = _normalize_slashes(os.path.dirname(safe_image_path))
    parent_url = (
        _build_folder_url(parent_relative, normalized_src)
        if parent_relative
        else ("/" if normalized_src == "external" else "/?src=internal")
    )

    folder_links = []
    if parent_relative:
        folder_links.append(
            {
                "name": os.path.basename(parent_relative) or parent_relative,
                "url": parent_url,
            }
        )
    else:
        root_name = (
            os.path.basename(
                os.path.normpath(
                    DB_route_external
                    if normalized_src == "external"
                    else DB_route_internal
                )
            )
            or "Root"
        )
        folder_links.append({"name": root_name, "url": parent_url})

    similar_items = _build_local_similar_items(
        target_path, base_dir, normalized_src, limit=6
    )

    metadata = {
        "name": file_name,
        "category": "image",
        "tags": [],
        "path": _build_image_url(safe_image_path, normalized_src),
        "thumbnail_route": source_url,
        "filesystem_path": os.path.abspath(target_path),
        "folders": folder_links,
        "similar": similar_items,
        "ext": file_ext or None,
    }

    image_data = {
        "name": file_name,
        "relative_path": safe_image_path,
        "source_url": source_url,
        "thumbnail_route": source_url,
        "original_url": None,
        "mime_type": mime_type,
        "size_bytes": file_size,
        "size_display": _human_readable_size(file_size),
        "modified_time": modified_time.strftime("%Y-%m-%d %H:%M"),
        "parent_url": parent_url,
        "download_url": source_url,
        "folders": folder_links,
        "ext": file_ext or None,
    }

    return metadata, image_data


def _load_chrome_bookmarks():
    if not os.path.exists(CHROME_BOOKMARK_PATH):
        return {}
    try:
        with open(CHROME_BOOKMARK_PATH, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError):
        abort(500, description="Failed to read Chrome bookmarks data")


def _find_chrome_node(bookmarks_root, path_parts):
    roots = bookmarks_root.get("roots", {}) if bookmarks_root else {}
    if not path_parts:
        return None, None, None

    first = path_parts[0]
    current = roots.get(first)
    if current is None:
        abort(404)

    parent = None
    parent_path = ""
    current_path = first

    for part in path_parts[1:]:
        if current.get("type") != "folder":
            abort(404)
        next_node = None
        for child in current.get("children", []):
            if child.get("id") == part:
                next_node = child
                break
        if next_node is None:
            abort(404)
        parent = current
        parent_path = current_path
        current = next_node
        current_path = f"{current_path}/{part}"

    return current, parent, parent_path


def get_chrome_bookmarks(folder_path=None):
    bookmarks = _load_chrome_bookmarks()
    roots = bookmarks.get("roots", {})
    safe_path = (folder_path or "bookmark_bar").strip("/")

    if not roots:
        abort(404)

    parts = [part for part in safe_path.split("/") if part]
    if not parts:
        abort(404)

    current, parent, parent_path = _find_chrome_node(bookmarks, parts)
    if current is None:
        abort(404)

    data = []
    current_name = current.get("name") or "(未命名資料夾)"
    metadata = {
        "name": current_name,
        "category": "chrome",
        "tags": ["chrome", "bookmarks"],
        "path": f"/chrome/{quote(safe_path, safe='/')}",
        "thumbnail_route": DEFAULT_THUMBNAIL_PATH,
        "filesystem_path": CHROME_BOOKMARK_PATH,
    }

    if parent:
        parent_name = parent.get("name") or "上一層"
        parent_url = (
            "/chrome/" if not parent_path else f"/chrome/{quote(parent_path, safe='/')}"
        )
        metadata["folders"] = [{"name": parent_name, "url": parent_url}]
    else:
        # 根節點時提供快速切換到其他根資料夾
        for key in ["bookmark_bar", "other", "synced"]:
            node = roots.get(key)
            if not node or key == parts[0]:
                continue
            node_name = node.get("name") or key.replace("_", " ").title()
            data.append(
                {
                    "name": f"📁 {node_name}",
                    "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
                    "url": f"/chrome/{quote(key, safe='/')}",
                    "item_path": None,
                    "media_type": "folder",
                    "ext": None,
                }
            )

    children = current.get("children", [])
    for child in children:
        child_type = child.get("type")
        if child_type == "folder":
            child_name = child.get("name") or "(未命名資料夾)"
            child_path = f"{safe_path}/{child.get('id')}"
            data.append(
                {
                    "name": child_name,
                    "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
                    "url": f"/chrome/{quote(child_path, safe='/')}",
                    "item_path": None,
                    "media_type": "folder",
                    "ext": None,
                }
            )
        elif child_type == "url":
            video = YoutubeVideo(child.get("url"))
            ext = "youtube" if video.id else None
            entry = Entry(
                name=child.get("name") or child.get("url"),
                thumbnail_path=video.thumbnail_url or DEFAULT_THUMBNAIL_PATH,
                url=child.get("url"),
                item_path=child.get("url"),
                media_type="bookmark",
                ext=ext,
            )
            data.append(entry)

    return metadata, data


def get_chrome_youtube_bookmarks():
    bookmarks = _load_chrome_bookmarks()
    roots = bookmarks.get("roots", {})
    results = []

    def _walk(node, path_labels):
        node_type = node.get("type")
        if node_type == "folder":
            label = node.get("name") or "(未命名資料夾)"
            new_path = path_labels + [label]
            for child in node.get("children", []):
                _walk(child, new_path)
        elif node_type == "url":
            url = node.get("url")
            video = YoutubeVideo(url)
            if video.id is None:
                return
            thumbnail = video.thumbnail_url or DEFAULT_THUMBNAIL_ROUTE
            label = node.get("name") or url
            results.append(
                {
                    "name": label,
                    "thumbnail_route": thumbnail,
                    "url": url,
                    "item_path": url,
                    "media_type": "bookmark",
                    "ext": "youtube",
                    "description": " / ".join(filter(None, path_labels)),
                }
            )

    for key in ["bookmark_bar", "other", "synced", "mobile"]:
        node = roots.get(key)
        if not node:
            continue
        root_label = node.get("name") or key.replace("_", " ").title()
        _walk(node, [root_label])

    metadata = {
        "name": "YouTube 書籤",
        "category": "chrome-youtube",
        "tags": ["chrome", "youtube", "bookmarks"],
        "path": "/chrome_youtube/",
        "thumbnail_route": DEFAULT_THUMBNAIL_PATH,
        "filesystem_path": CHROME_BOOKMARK_PATH,
    }

    return metadata, results


def _extract_folder_ids(raw_folders):
    """
    將 Eagle 回傳的 folder 資訊整理成 id list。
    """
    if not raw_folders:
        return []

    ids = OrderedDict()

    if not isinstance(raw_folders, (list, tuple, set)):
        raw_folders = [raw_folders]

    for entry in raw_folders:
        folder_id = None
        if isinstance(entry, str):
            folder_id = entry
        elif isinstance(entry, dict):
            folder_id = (
                entry.get("id") or entry.get("folderId") or entry.get("folder_id")
            )
        if folder_id:
            folder_id = str(folder_id).strip()
            if folder_id:
                ids.setdefault(folder_id, None)

    return list(ids.keys())


def _build_eagle_folder_links(folder_ids):
    """
    將 folder id 轉換成可供前端使用的連結資訊。
    """
    folder_ids = _extract_folder_ids(folder_ids)
    if not folder_ids:
        return []

    try:
        df = eg.folders.get_df_all(flatten=True)
    except Exception:
        df = None

    lookup = {}
    if df is not None and getattr(df, "empty", True) is False:
        for _, row in df.iterrows():
            row_id = str(row.get("id") or "").strip()
            if not row_id:
                continue
            lookup[row_id] = row.get("name") or row_id

    links = []
    seen = OrderedDict()
    for folder_id in folder_ids:
        if folder_id in seen:
            continue
        seen[folder_id] = None
        folder_name = lookup.get(folder_id, folder_id)
        links.append(
            {"id": folder_id, "name": folder_name, "url": f"/EAGLE_folder/{folder_id}/"}
        )

    links.sort(key=lambda item: item["name"].lower())
    return links


def _normalize_item_tags(raw_tags):
    """
    將 Eagle item 的標籤轉換成字串 list。
    """
    if not raw_tags:
        return []

    tags = OrderedDict()
    if isinstance(raw_tags, str):
        raw_tags = [raw_tags]

    for entry in raw_tags:
        tag = None
        if isinstance(entry, str):
            tag = entry
        elif isinstance(entry, dict):
            tag = entry.get("name") or entry.get("tag")
        if tag:
            normalized = tag.strip()
            if normalized:
                tags.setdefault(normalized, None)

    return list(tags.keys())


def _build_local_similar_items(target_path, base_dir, src, limit=6):
    """
    根據同資料夾內容挑選相似的本地項目。
    """
    parent_dir = os.path.dirname(target_path)
    try:
        entries = os.listdir(parent_dir)
    except (FileNotFoundError, PermissionError):
        return []

    candidates = []
    for entry in entries:
        if entry.startswith("."):
            continue
        abs_entry = os.path.join(parent_dir, entry)
        if abs_entry == target_path or not os.path.isfile(abs_entry):
            continue

        try:
            rel_entry = os.path.relpath(abs_entry, base_dir)
        except ValueError:
            continue
        rel_entry = _normalize_slashes(rel_entry)

        if FileChecker.is_image(entry):
            candidates.append(
                {
                    "id": rel_entry,
                    "name": os.path.splitext(entry)[0] or entry,
                    "path": _build_image_url(rel_entry, src),
                    "thumbnail_route": _build_file_route(abs_entry, src),
                    "media_type": "image",
                    "ext": os.path.splitext(entry)[1].lstrip(".").lower() or None,
                }
            )
        elif FileChecker.is_video(entry):
            candidates.append(
                {
                    "id": rel_entry,
                    "name": os.path.splitext(entry)[0] or entry,
                    "path": _build_video_url(rel_entry, src),
                    "thumbnail_route": _find_video_thumbnail(abs_entry, src),
                    "media_type": "video",
                    "ext": os.path.splitext(entry)[1].lstrip(".").lower() or None,
                }
            )

    if not candidates:
        return []

    sample_size = min(limit, len(candidates))
    if sample_size <= 0:
        return []

    return random.sample(candidates, sample_size)


def _build_eagle_similar_items(current_item_id, tags, folder_ids, limit=6):
    """
    根據標籤或資料夾推薦相似項目。
    """
    candidate_map = OrderedDict()

    def _accumulate_from_response(response):
        if response.get("status") != "success":
            return
        for raw in response.get("data", []) or []:
            other_id = raw.get("id")
            if not other_id or other_id == current_item_id:
                continue
            if other_id in candidate_map:
                continue
            candidate_map[other_id] = raw

    primary_tags = tags[:2] if tags else []
    for tag in primary_tags:
        try:
            resp = eg.list_items(tags=[tag], limit=120, orderBy="MODIFIEDDATE")
        except Exception:
            continue
        _accumulate_from_response(resp)
        if len(candidate_map) >= limit * 2:
            break

    if not candidate_map and folder_ids:
        primary_folders = folder_ids[:2]
        for folder_id in primary_folders:
            try:
                resp = eg.list_items(
                    folders=[folder_id], limit=120, orderBy="MODIFIEDDATE"
                )
            except Exception:
                continue
            _accumulate_from_response(resp)
            if len(candidate_map) >= limit * 2:
                break

    if not candidate_map:
        return []

    candidate_list = list(candidate_map.values())
    sample_size = min(limit, len(candidate_list))
    if sample_size == 0:
        return []

    sampled_raw = random.sample(candidate_list, sample_size)
    formatted_candidates = _format_eagle_items(sampled_raw)
    formatted_map = {
        item["id"]: item for item in formatted_candidates if item.get("id")
    }

    similar_items = []
    for raw in sampled_raw:
        item_id = raw.get("id")
        formatted = formatted_map.get(item_id)
        if not formatted:
            continue
        media_type = formatted.get("media_type")
        detail_path = (
            f"/EAGLE_video/{item_id}/"
            if media_type == "video"
            else f"/EAGLE_image/{item_id}/"
        )
        similar_items.append(
            {
                "id": item_id,
                "name": formatted.get("name") or "Untitled",
                "path": detail_path,
                "thumbnail_route": formatted.get("thumbnail_route")
                or DEFAULT_THUMBNAIL_ROUTE,
                "media_type": media_type,
                "ext": formatted.get("ext"),
            }
        )

    return similar_items


def _format_eagle_items(image_items):
    """
    將 Eagle 圖片清單格式化成 EAGLE API 樣式的 data list。
    """
    image_items.sort(key=lambda x: x.get("name", ""))  # 按名稱排序
    data = []

    base = eg.get_current_library_path()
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


def get_subfolders_info(folder_id):
    """
    根據指定的 folder_id，取出其 children（子資料夾 id list），
    並組成符合前端展示格式的 list of dict。
    """
    df = eg.folders.get_df()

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
        folder_response = eg.list_items(folders=[child_id])
        thumbnail_route = DEFAULT_THUMBNAIL_ROUTE
        if folder_response.get("status") == "success" and folder_response.get("data"):
            first_img = folder_response["data"][0]
            image_id = first_img["id"]
            image_name = first_img["name"]
            image_ext = first_img["ext"]
            base = eg.get_current_library_path()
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
