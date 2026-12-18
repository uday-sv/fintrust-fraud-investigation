from dataclasses import dataclass
from pathlib import Path
import re

from app.schemas.policy import PolicyCitation


@dataclass(frozen=True)
class PolicyChunk:
    citation: PolicyCitation
    text: str
    source_path: str


_DOCUMENT_ID = re.compile(r"^Document ID:\s*(\S+)\s*$", re.M)
_VERSION = re.compile(r"^Version:\s*(\S+)\s*$", re.M)
_SECTION = re.compile(r"^##\s+(\d+)\.\s+(.+?)\s*$", re.M)


def load_policy_chunks(policy_dir: str | Path) -> list[PolicyChunk]:
    chunks: list[PolicyChunk] = []
    for path in sorted(Path(policy_dir).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        document_id = _required_match(_DOCUMENT_ID, text, path)
        version = _required_match(_VERSION, text, path)
        sections = list(_SECTION.finditer(text))
        if not sections:
            raise ValueError(f"policy document has no numbered sections: {path}")
        for index, match in enumerate(sections):
            section_number = match.group(1)
            section_title = match.group(2)
            body_start = match.end()
            body_end = sections[index + 1].start() if index + 1 < len(sections) else len(text)
            body = text[body_start:body_end].strip()
            chunk_id = f"C{section_number}"
            citation_id = f"{document_id}:{version}:{section_number}:{chunk_id}"
            chunks.append(
                PolicyChunk(
                    citation=PolicyCitation(
                        citation_id=citation_id,
                        document=document_id,
                        version=version,
                        section=section_number,
                        chunk=chunk_id,
                    ),
                    text=f"{section_title}\n{body}",
                    source_path=str(path),
                )
            )
    return chunks


def _required_match(pattern: re.Pattern[str], text: str, path: Path) -> str:
    match = pattern.search(text)
    if not match:
        raise ValueError(f"policy metadata missing in {path}")
    return match.group(1)
