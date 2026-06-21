from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, List
from datetime import datetime


class Quote(BaseModel):
    text: str
    author: str
    tags: List[str] = Field(default_factory=list)


class PriceResult(BaseModel):
    url: str
    title: Optional[str] = None
    price: Optional[str] = None
    currency: Optional[str] = None
    scraped_at: datetime = Field(default_factory=datetime.now)


class APIResponse(BaseModel):
    success: bool
    count: int
    data: list
    cached: bool = False
    scraped_at: datetime = Field(default_factory=datetime.now)