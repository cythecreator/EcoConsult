from pydantic import BaseModel, field_validator
from typing import Optional, List


class AuditInput(BaseModel):
    postal_code: str
    building_type: str
    floor_area_m2: float
    year_built: int
    heating_system: str
    cooling_system: str
    lighting_type: Optional[str] = "Unknown"
    renovation_status: Optional[str] = "No"
    window_to_wall_ratio: Optional[float] = 0.3
    structural_material: Optional[str] = "Unknown"
    uploaded_pdfs: Optional[List[str]] = []

    @field_validator("postal_code")
    @classmethod
    def validate_postal_code(cls, v: str) -> str:
        cleaned = v.replace(" ", "").upper()
        if len(cleaned) < 3:
            raise ValueError("Postal code must be at least 3 characters.")
        return cleaned

    @field_validator("floor_area_m2")
    @classmethod
    def validate_area(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Gross floor area must be positive.")
        return v

    @field_validator("year_built")
    @classmethod
    def validate_year(cls, v: int) -> int:
        if not (1850 <= v <= 2025):
            raise ValueError("Year built must be between 1850 and 2025.")
        return v
