from enum import Enum
from typing import TypeAlias

from ..eagle_api.types import Extension



class ImageType(Extension, Enum):
    PNG = "png"
    JPG = "jpg"
    JPEG = "jpeg"
    GIF = "gif"
    WEBP = "webp"


class VideoType(Extension, Enum):
    MP4 = "mp4"
    MOV = "mov"
    AVI = "avi"
    MKV = "mkv"
    WEBM = "webm"
    M4V = "m4v"