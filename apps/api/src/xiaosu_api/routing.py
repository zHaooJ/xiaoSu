from fastapi import FastAPI
from fastapi.routing import APIRouter


def include_router_eager(app: FastAPI, router: APIRouter) -> None:
    for route in router.routes:
        app.router.routes.append(route)
