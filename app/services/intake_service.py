from app.llm.base import StructuredLLM
from app.llm.errors import LLMError, LLMValidationError
from app.llm.fake import FakeLLM
from app.llm.injection import detect_prompt_injection
from app.llm.prompts import build_intake_prompt
from app.schemas.api import CaseCreateRequest, CaseRecord
from app.schemas.intake import ComplaintIntakeOutput


class IntakeService:
    def __init__(self, llm: StructuredLLM):
        self.llm = llm

    def extract(self, case: CaseCreateRequest | CaseRecord) -> ComplaintIntakeOutput:
        prompt = build_intake_prompt(case)
        try:
            output = self.llm.generate_json(
                prompt,
                ComplaintIntakeOutput,
                operation="complaint-intake-extraction",
            )
            extracted = ComplaintIntakeOutput.model_validate(output)
        except LLMValidationError:
            extracted = self._fallback(case, "llm_schema_validation_failed")
        except LLMError:
            extracted = self._fallback(case, "llm_unavailable")
        flags = _deduplicate(
            extracted.input_validation_flags + detect_prompt_injection(case.complaint_text)
        )
        return extracted.model_copy(update={"input_validation_flags": flags})

    def _fallback(
        self, case: CaseCreateRequest | CaseRecord, flag: str
    ) -> ComplaintIntakeOutput:
        extracted = FakeLLM().extract_complaint(
            case.complaint_text,
            allegation_type=case.allegation_type,
        )
        return extracted.model_copy(
            update={
                "input_validation_flags": _deduplicate(
                    extracted.input_validation_flags + [flag]
                )
            }
        )


def _deduplicate(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))
