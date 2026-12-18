from pathlib import Path
import re


def test_four_synthetic_policy_documents_have_metadata_and_sections():
    policy_dir = Path("data/policies")
    files = sorted(policy_dir.glob("*.md"))
    assert len(files) == 4
    for path in files:
        text = path.read_text()
        assert "Document ID:" in text
        assert "Version:" in text
        assert "synthetic" in text.lower()
        assert len(re.findall(r"^## \d+\.", text, flags=re.M)) >= 5
        assert "automatic refunds" in text or "automatic transaction reversal" in text or "automated" in text
