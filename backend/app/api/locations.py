"""A user's saved locations."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.chat import SavedLocation
from app.models.user import User
from app.schemas.chat import LocationCreate, LocationOut

router = APIRouter(prefix="/locations", tags=["locations"])

MAX_LOCATIONS = 20


@router.get("", response_model=List[LocationOut])
def list_locations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(
        select(SavedLocation).where(SavedLocation.user_id == user.id).order_by(SavedLocation.id)
    ).all()


@router.post("", response_model=LocationOut, status_code=status.HTTP_201_CREATED)
def add_location(body: LocationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    count = len(db.scalars(select(SavedLocation.id).where(SavedLocation.user_id == user.id)).all())
    if count >= MAX_LOCATIONS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"You can save up to {MAX_LOCATIONS} locations.")
    loc = SavedLocation(user_id=user.id, **body.model_dump())
    db.add(loc)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "This location is already saved.")
    return loc


@router.delete("/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_location(location_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    loc = db.scalar(
        select(SavedLocation).where(SavedLocation.id == location_id, SavedLocation.user_id == user.id)
    )
    if loc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Location not found.")
    db.delete(loc)
    db.commit()
