import json
from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from app.domain.enums import AllegationType
from app.llm.fake import FakeLLM


class FakeAdkLlm(BaseLlm):
    call_count: int = 0

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        self.call_count += 1
        payload = _latest_case_payload(llm_request)
        complaint = payload.get("complaint_text", "")
        allegation = AllegationType(payload.get("allegation_type", "unauthorized"))
        output = FakeLLM().extract_complaint(complaint, allegation_type=allegation)
        yield LlmResponse(
            content=types.Content(
                role="model",
                parts=[types.Part.from_text(text=output.model_dump_json())],
            )
        )


def _latest_case_payload(llm_request: LlmRequest) -> dict:
    for content in reversed(llm_request.contents):
        for part in content.parts or []:
            text = getattr(part, "text", None)
            if not text:
                continue
            try:
                payload = json.loads(text)
            except json.JSONDecodeError:
                continue
            if "case_id" in payload:
                return payload
    return {}
