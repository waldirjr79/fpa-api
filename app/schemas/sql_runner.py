from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

class SQLRunRequest(BaseModel):
    sql: str = Field(..., min_length=10, description="Somente SELECT/CTE. Use bind params :param")
    params: Dict[str, Any] = Field(default_factory=dict)
    limit: int = Field(5000, ge=1, le=50000)
    timeout_s: int = Field(30, ge=1, le=120)

class SQLRunResponse(BaseModel):
    rowcount: int
    rows: List[Dict[str, Any]]