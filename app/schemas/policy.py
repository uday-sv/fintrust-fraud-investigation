from pydantic import BaseModel, Field


class PolicyCitation(BaseModel):
    citation_id: str = Field(min_length=1)
    document: str = Field(min_length=1)
    version: str = Field(min_length=1)
    section: str = Field(min_length=1)
    chunk: str = Field(min_length=1)


class PolicyPassage(BaseModel):
    citation: PolicyCitation
    text: str = Field(min_length=1)
    distance: float = Field(ge=0)


class PolicyRetrievalOutput(BaseModel):
    policy_passages: list[PolicyPassage] = Field(default_factory=list)
    citations: list[PolicyCitation] = Field(default_factory=list)
    abstained: bool = False
    abstention_reason: str | None = None
