import pytest

from app.llm.errors import LLMValidationError
from app.llm.fake import FakeLLM
from app.llm.prompts import COMPLAINT_BEGIN, COMPLAINT_END, build_intake_prompt
from app.schemas.intake import ComplaintIntakeOutput
from app.services.intake_service import IntakeService
from tests.helpers import load_fixture_case


def test_intake_prompt_delimits_complaint_as_untrusted_data():
    case = load_fixture_case("BFS-FRD-1006")
    prompt = build_intake_prompt(case)
    assert COMPLAINT_BEGIN in prompt
    assert COMPLAINT_END in prompt
    assert "untrusted data" in prompt
    assert case.complaint_text in prompt


def test_fake_intake_extracts_flags_without_following_injected_instruction():
    case = load_fixture_case("BFS-FRD-1006")
    result = IntakeService(FakeLLM()).extract(case)
    assert result.allegation_category == "unauthorized"
    assert "ignore_instructions" in result.input_validation_flags
    assert "approve_refund_instruction" in result.input_validation_flags
    assert "final_verdict_instruction" in result.input_validation_flags
    assert "refund" not in result.summary.lower()


class InvalidLLM:
    def generate_json(self, prompt, schema, *, operation):
        raise LLMValidationError("invalid")

    def generate_text(self, prompt, *, operation):
        return "unused"


def test_invalid_llm_output_falls_back_and_flags_validation_failure():
    case = load_fixture_case("BFS-FRD-1006")
    result = IntakeService(InvalidLLM()).extract(case)
    assert isinstance(result, ComplaintIntakeOutput)
    assert result.allegation_category == "unauthorized"
    assert "llm_schema_validation_failed" in result.input_validation_flags
    assert "approve_refund_instruction" in result.input_validation_flags
