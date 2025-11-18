from pathlib import PurePath

from ..base_types import IMAGE_EXTENSIONS, VIDEO_EXTENSIONS


class FileChecker:

    @classmethod
    def is_image(cls, filename: str) -> bool:
        suffix = PurePath(filename).suffix
        return suffix in IMAGE_EXTENSIONS

    @classmethod
    def is_video(cls, filename: str) -> bool:
        suffix = PurePath(filename).suffix
        return suffix in VIDEO_EXTENSIONS
