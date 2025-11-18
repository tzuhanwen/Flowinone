import os

from .checkers import FileChecker


def _build_image_entry(display_name, abs_path, rel_path, src):
    file_route = _build_file_route(abs_path, src)
    ext = os.path.splitext(display_name)[1].lstrip(".").lower()
    return {
        "name": display_name,
        "thumbnail_route": file_route,
        "url": _build_image_url(rel_path, src),
        "item_path": os.path.abspath(abs_path),
        "media_type": "image",
        "ext": ext or None,
    }


def _build_video_entry(display_name, abs_path, rel_path, src):
    ext = os.path.splitext(display_name)[1].lstrip(".").lower()
    return {
        "name": display_name,
        "thumbnail_route": _find_video_thumbnail(abs_path, src),
        "url": _build_video_url(rel_path, src),
        "item_path": os.path.abspath(abs_path),
        "media_type": "video",
        "ext": ext or None,
    }


def _collect_directory_entries(base_dir, relative_path, src):
    normalized_src = _normalize_source(src)
    target_dir = os.path.join(base_dir, relative_path) if relative_path else base_dir
    if not os.path.isdir(target_dir):
        abort(404)

    try:
        entries = sorted(os.listdir(target_dir))
    except FileNotFoundError:
        abort(404)

    folders, files = [], []
    for entry in entries:
        if entry.startswith("."):
            continue
        abs_entry = os.path.join(target_dir, entry)
        rel_entry = os.path.relpath(abs_entry, base_dir)
        rel_entry = _normalize_slashes(rel_entry)

        if os.path.isdir(abs_entry):
            folders.append(
                _build_folder_entry(entry, abs_entry, rel_entry, normalized_src)
            )
        elif FileChecker.is_image(entry):
            files.append(
                _build_image_entry(entry, abs_entry, rel_entry, normalized_src)
            )
        elif FileChecker.is_video(entry):
            files.append(
                _build_video_entry(entry, abs_entry, rel_entry, normalized_src)
            )

    return folders + files
