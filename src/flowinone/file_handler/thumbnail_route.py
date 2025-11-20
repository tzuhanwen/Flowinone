import os

from ..base_types import IMAGE_EXTENSIONS
from ..file_types import DEFAULT_THUMBNAIL_PATH, DEFAULT_VIDEO_THUMBNAIL_PATH
from .checkers import FileChecker


def _find_video_thumbnail(abs_video_path, src):
    base, _ = os.path.splitext(abs_video_path)
    candidates = []
    for ext in IMAGE_EXTENSIONS:
        candidates.append(f"{base}_thumbnail.{ext}")
        candidates.append(f"{base}.{ext}")

    for candidate in candidates:
        if os.path.isfile(candidate):
            return _build_file_route(candidate, src)

    return DEFAULT_VIDEO_THUMBNAIL_PATH


def _find_directory_thumbnail(abs_folder_path, src):
    for dirpath, _dirnames, filenames in os.walk(abs_folder_path):
        for file_name in sorted(filenames):
            abs_file_path = os.path.join(dirpath, file_name)
            if FileChecker.is_image(file_name):
                return _build_file_route(abs_file_path, src)
            if FileChecker.is_video(file_name):
                return _find_video_thumbnail(abs_file_path, src)
    return DEFAULT_THUMBNAIL_ROUTE
