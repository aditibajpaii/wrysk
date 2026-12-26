from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from importlib.metadata import version
from pathlib import Path

import httpx2
from fastapi import FastAPI

from wrysk.api import agent, economics, evidence, orders
from wrysk.api.backend import Backend, load_backend
from wrysk.settings import Settings
from wrysk.workspace import Workspace

WEB_APP = Path("web/dist")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[dict[str, Backend]]:
    with httpx2.Client(timeout=20.0) as http:
        yield {"backend": load_backend(Workspace(Path.cwd()), Settings(), http)}


app = FastAPI(
    title="WRYSK",
    version=version("wrysk"),
    lifespan=lifespan,
    generate_unique_id_function=lambda route: route.name,
)
for module in (orders, economics, evidence, agent):
    app.include_router(module.router, prefix="/api")
if WEB_APP.is_dir():
    app.frontend("/", directory=WEB_APP, fallback="index.html")
