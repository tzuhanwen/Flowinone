import os
import platform
import random
import subprocess
from urllib.parse import unquote
from flask import (
    render_template,
    abort,
    send_from_directory,
    request,
    redirect,
    url_for,
)
# from ..file_handler import (
#     get_all_folders_info,
#     get_folder_images,
#     get_image_details,
#     get_video_details,
#     get_eagle_folders,
#     get_eagle_tags,
#     search_eagle_items,
#     get_eagle_stream_items,
# )
from config import DB_route_internal, DB_route_external

from . import chrome, eagle



#
from .root import router as root_router
from .eagle import app as eagle_app

__all__ = ["root_router", "eagle_app"]


def _path_is_within_roots(target_path, roots):
    """Ensure the requested path stays inside one of the configured roots."""
    try:
        normalized_target = os.path.abspath(target_path)
        for root in roots:
            if not root:
                continue
            normalized_root = os.path.abspath(root)
            if (
                os.path.commonpath([normalized_target, normalized_root])
                == normalized_root
            ):
                return True
    except ValueError:
        return False
    return False


def _open_in_file_manager(target_path):
    """Open a folder in the host file manager."""
    system = platform.system()
    if system == "Darwin":
        subprocess.Popen(["open", target_path])
    elif system == "Windows":
        os.startfile(target_path)  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open", target_path])


def register_routes_debug(app):
    @app.route("/debug/")
    def debug_print():
        # df_folders_info = eg.folders.get_df()
        # print(df_folders_info.shape)
        # print(df_folders_info.columns)
        df_to_post = [
            {
                "author": "Lynn",
                "title": "Blog Post 1",
                "content": "First post content",
                "date_posted": "September 3, 2018",
            },
            {
                "author": "Lydia",
                "title": "Blog Post 2",
                "content": "Second post content",
                "date_posted": "September 6, 2018",
            },
        ]
        return render_template(
            "test_arg.html", title="All in One", df_to_post=df_to_post
        )


def register_routes(app):
    """
    註冊 Flask 路由
    """

    
    @app.route("/both/<path:folder_path>/")
    def view_both(folder_path):
        """
        取得指定資料夾內的所有圖片
        src: internal or external
        """
        source = request.args.get("src", "external")

        metadata, data = get_folder_images(folder_path, source)
        return render_template("view_both.html", metadata=metadata, data=data)

    @app.route("/grid/<path:folder_path>/")
    def view_grid(folder_path):
        """取得指定資料夾內的所有圖片（Grid 模式）"""
        metadata, data = get_folder_images(folder_path)
        return render_template("view_grid.html", metadata=metadata, data=data)

    @app.route("/slide/<path:folder_path>/")
    def view_slide(folder_path):
        """取得指定資料夾內的所有圖片（Slide 模式）"""
        metadata, data = get_folder_images(folder_path)
        return render_template("view_slide.html", metadata=metadata, data=data)



    @app.route("/serve_image/<path:image_path>")
    def serve_image_by_full_path(image_path):
        """提供靜態圖片服務"""
        directory, filename = os.path.split(image_path)
        print(directory, filename)
        directory = "/" + directory
        return send_from_directory(directory, filename)

    @app.route("/video/<path:video_path>")
    def view_video(video_path):
        """顯示影片播放頁面"""
        source = request.args.get("src", "external")
        metadata, video = get_video_details(video_path, source)
        return render_template("video_player.html", metadata=metadata, video=video)

    @app.route("/image/<path:image_path>")
    def view_image(image_path):
        """顯示圖片展示頁面"""
        source = request.args.get("src", "external")
        metadata, image = get_image_details(image_path, source)
        return render_template("image_viewer.html", metadata=metadata, image=image)

    @app.route("/search")
    def search_eagle():
        """使用 Eagle API 搜尋並顯示結果。"""
        keyword = request.args.get("query", "").strip()
        if not keyword:
            return redirect(request.referrer or url_for("index"))

        metadata, data = search_eagle_items(keyword)

        current_url = request.full_path
        if current_url and current_url.endswith("?"):
            current_url = current_url[:-1]

        for item in data:
            if item.get("media_type") == "video" and item.get("id"):
                item["url"] = url_for(
                    "view_eagle_video", item_id=item["id"], return_to=current_url
                )
            elif item.get("media_type") == "image" and item.get("id"):
                item["url"] = url_for(
                    "view_eagle_image", item_id=item["id"], return_to=current_url
                )

        return render_template("view_both.html", metadata=metadata, data=data)
