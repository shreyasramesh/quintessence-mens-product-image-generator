"""Pydantic models for image generation"""

from typing import Optional
from pydantic import BaseModel


class VariationAttributes(BaseModel):
    """Attributes for a specific variation of a clothing item."""
    color: str
    pattern: str
    fit: str
    texture: Optional[str] = None
