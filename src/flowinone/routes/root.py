from pathlib import Path

from fastapi import APIRouter, Request, HTTPException
from fastapi.templating import Jinja2Templates

router = APIRouter(prefix="")

templates = Jinja2Templates(directory="templates")


@router.get("/health", name="health")
def health():
    return {"status": "ok"}


@router.get("/")
async def index(request: Request):
    """探索 Eagle 資料庫的首頁推薦"""

    return templates.TemplateResponse(
        request,
        "index.html",
    )

    hero_item = None
    featured_media = []
    random_images = []
    random_videos = []
    random_folders = []
    eagle_tags = []
    curated_clusters = []

    try:
        hero_payload = get_eagle_stream_items(offset=0, limit=10)
        if hero_payload:
            hero_item = hero_payload[0]
            featured_media = hero_payload[1:5]

        image_payload = get_eagle_stream_items(offset=20, limit=40)
        image_only = [
            item for item in image_payload if item.get("media_type") == "image"
        ]
        video_only = [
            item for item in image_payload if item.get("media_type") == "video"
        ]

        if image_only:
            random_images = random.sample(image_only, min(8, len(image_only)))
        if video_only:
            random_videos = random.sample(video_only, min(4, len(video_only)))

        try:
            _, folder_data = eagle_api.get_library_info(raise_on_error=True)
        
        except Exception as e:
            traceback.print_exc()
            abort(500, description=str(e))

        _, folder_data = get_eagle_folders()
        if folder_data:
            random_folders = random.sample(folder_data, min(6, len(folder_data)))

        tag_metadata, tag_data = get_eagle_tags()
        eagle_tags = (
            random.sample(tag_data, min(20, len(tag_data))) if tag_data else []
        )

        if folder_data:
            clusters_map = {}
            for folder in folder_data:
                prefix = folder.get("name", "").split()[0]
                if not prefix:
                    continue
                clusters_map.setdefault(prefix, []).append(folder)

            for key, items in clusters_map.items():
                if len(items) < 2:
                    continue
                curated_clusters.append(
                    {"title": f"{key} 精選合集", "items": items[:5]}
                )

        random.shuffle(curated_clusters)
        curated_clusters = curated_clusters[:3]

    except Exception:
        pass

    return render_template(
        "index.html",
        hero_item=hero_item,
        featured_media=featured_media,
        random_images=random_images,
        random_videos=random_videos,
        random_folders=random_folders,
        eagle_tags=eagle_tags,
        curated_clusters=curated_clusters,
    )





@router.get("/filesystem")
async def open_filesystem_path(request: Request, path: Path | None):
    """Open the requested path in the local file manager."""

    if path is None:
        raise HTTPException(400)

    if not path.exists():
        raise HTTPException(404)

    decoded_path = os.path.abspath(unquote(raw_path))
    if not os.path.exists(decoded_path):
        abort(404)

    allowed_roots = [DB_route_external, DB_route_internal]
    if not _path_is_within_roots(decoded_path, allowed_roots):
        abort(403)

    target_directory = (
        decoded_path
        if os.path.isdir(decoded_path)
        else os.path.dirname(decoded_path)
    )
    if not target_directory:
        abort(404)

    try:
        _open_in_file_manager(target_directory)
    except Exception as exc:
        abort(500, description=f"Failed to open path: {exc}")

    return redirect(request.referrer or url_for("index"))
