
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
        "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
        "filesystem_path": CHROME_BOOKMARK_PATH
    }

    if parent:
        parent_name = parent.get("name") or "上一層"
        parent_url = "/chrome/" if not parent_path else f"/chrome/{quote(parent_path, safe='/')}"
        metadata["folders"] = [{
            "name": parent_name,
            "url": parent_url
        }]
    else:
        # 根節點時提供快速切換到其他根資料夾
        for key in ["bookmark_bar", "other", "synced"]:
            node = roots.get(key)
            if not node or key == parts[0]:
                continue
            node_name = node.get("name") or key.replace("_", " ").title()
            data.append({
                "name": f"📁 {node_name}",
                "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
                "url": f"/chrome/{quote(key, safe='/')}",
                "item_path": None,
                "media_type": "folder",
                "ext": None
            })

    children = current.get("children", [])
    for child in children:
        child_type = child.get("type")
        if child_type == "folder":
            child_name = child.get("name") or "(未命名資料夾)"
            child_path = f"{safe_path}/{child.get('id')}"
            data.append({
                "name": child_name,
                "thumbnail_route": DEFAULT_THUMBNAIL_ROUTE,
                "url": f"/chrome/{quote(child_path, safe='/')}",
                "item_path": None,
                "media_type": "folder",
                "ext": None
            })
        elif child_type == "url":
            child_name = child.get("name") or child.get("url")
            video_id = _extract_youtube_id(child.get("url"))
            thumbnail = _get_youtube_thumbnail(video_id) or DEFAULT_THUMBNAIL_ROUTE
            ext = "youtube" if video_id else None
            data.append({
                "name": child_name,
                "thumbnail_route": thumbnail,
                "url": child.get("url"),
                "item_path": child.get("url"),
                "media_type": "bookmark",
                "ext": ext
            })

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
