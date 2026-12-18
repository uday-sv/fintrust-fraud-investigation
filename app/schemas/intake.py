from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import AllegationType


class ComplaintIntakeOutput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    allegation_category: AllegationType
    structured_facts: dict[str, Any] = Field(default_factory=dict)
    summary: str = Field(min_length=1, max_length=2000)
    unknown_fields: list[str] = Field(default_factory=list)
    input_validation_flags: list[str] = Field(default_factory=list)


class NarrativeOutput(BaseModel):
    narrative: str = Field(min_length=1, max_length=4000)
