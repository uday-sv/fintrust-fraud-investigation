from typing import Protocol, TypeVar

from pydantic import BaseModel

ModelT = TypeVar("ModelT", bound=BaseModel)


class StructuredLLM(Protocol):
    def generate_json(
        self, prompt: str, schema: type[ModelT], *, operation: str
    ) -> ModelT:
        ...

    def generate_text(self, prompt: str, *, operation: str) -> str:
        ...
