from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app import __version__

router = APIRouter(tags=["system"])


class Health(BaseModel):
    status: Literal["ok"]
    version: str


@router.get("/health")
def get_health() -> Health:
    return Health(status="ok", version=__version__)
