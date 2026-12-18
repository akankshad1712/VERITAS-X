from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.security import require_api_key
from app.db.session import get_db

DbSession = Annotated[Session, Depends(get_db)]
Authenticated = Annotated[str, Depends(require_api_key)]
