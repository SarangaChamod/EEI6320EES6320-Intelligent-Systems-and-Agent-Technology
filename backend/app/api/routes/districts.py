from typing import Annotated, Iterator

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.db.database import get_session
from database.models import District

router = APIRouter()


class DistrictResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    province: str


def session_for(request: Request) -> Iterator[Session]:
    yield from get_session(request.app.state.database_path)


@router.get("", response_model=list[DistrictResponse])
def list_districts(session: Annotated[Session, Depends(session_for)]) -> list[District]:
    return list(session.query(District).order_by(District.name).all())
