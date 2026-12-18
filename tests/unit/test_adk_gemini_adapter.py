import asyncio
import json

from google.adk.models.llm_request import LlmRequest
from google.genai import types

from app.llm.adk_gemini import GeminiAdkLlm
from app.llm.fake import FakeLLM
from tests.helpers import load_fixture_case


def test_gemini_adk_adapter_delegates_to_structured_llm():
    llm = FakeLLM()
    adapter = GeminiAdkLlm(model="gemini-test", llm=llm)
    case = load_fixture_case("BFS-FRD-1001")
    persisted_payload = case.model_dump(mode="json") | {
        "status": "INVESTIGATING",
        "created_at": "2026-12-18T00:00:00Z",
        "updated_at": "2026-12-18T00:00:00Z",
    }
    request = LlmRequest(
        contents=[
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=json.dumps(persisted_payload))],
            )
        ]
    )

    async def collect():
        return [
            response
            async for response in adapter.generate_content_async(request)
        ]

    responses = asyncio.run(collect())
    text = responses[0].content.parts[0].text
    payload = json.loads(text)

    assert llm.call_count == 1
    assert payload["allegation_category"] == "unauthorized"
