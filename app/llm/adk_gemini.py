from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from pydantic import PrivateAttr

from app.llm.adk_fake import _latest_case_payload
from app.llm.base import StructuredLLM
from app.llm.prompts import build_intake_prompt
from app.schemas.api import CaseCreateRequest
from app.schemas.intake import ComplaintIntakeOutput


class GeminiAdkLlm(BaseLlm):
    _llm: StructuredLLM = PrivateAttr()

    def __init__(self, model: str, llm: StructuredLLM):
        super().__init__(model=model)
        self._llm = llm

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        payload = _latest_case_payload(llm_request)
        allowed = set(CaseCreateRequest.model_fields)
        case = CaseCreateRequest.model_validate(
            {key: value for key, value in payload.items() if key in allowed}
        )
        output = self._llm.generate_json(
            build_intake_prompt(case),
            ComplaintIntakeOutput,
            operation="complaint-intake-extraction",
        )
        yield LlmResponse(
            content=types.Content(
                role="model",
                parts=[types.Part.from_text(text=output.model_dump_json())],
            )
        )
