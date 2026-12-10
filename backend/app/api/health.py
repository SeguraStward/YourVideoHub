from typing import Literal

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app import __version__
from app.api.dependencies import ServicesDep
from app.api.problems import problem

router = APIRouter(tags=["system"])


class Health(BaseModel):
    status: Literal["ok"]
    version: str
    database: Literal["ok"]


@router.get(
    "/health", response_model=Health, responses={503: {"description": "Database unreachable"}}
)
def get_health(services: ServicesDep) -> Health | JSONResponse:
    if not services.database_ok():
        return problem(503, "The database is not reachable.", "database_unreachable")
    return Health(status="ok", version=__version__, database="ok")
