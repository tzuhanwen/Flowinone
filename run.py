import logging
import os
import uvicorn

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

# from flowinone.routes import register_routes, register_routes_debug
from flowinone.routes import root_router, eagle_app

# from .utils import register_routes as utils_register_routes
# utils_register_routes(app, chrome.reg.routes)
# utils_register_routes(app, eagle.reg.routes)

logger = logging.getLogger(__name__)

app = FastAPI()

app.mount(
    "/static", 
    StaticFiles(directory="static"),
    name="static"
)

app.include_router(root_router)
app.mount("/eagle", eagle_app)

# 註冊所有路由
# register_routes(app)
# register_routes_debug(app)


if __name__ == "__main__":
    
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s:%(lineno)d | %(message)s")
    logger.info(f"start uvicorn, {os.getcwd() =}")
    
    uvicorn.run("run:app")
    # uvicorn.run("run:app", reload=True)