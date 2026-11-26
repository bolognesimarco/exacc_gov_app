import re
from dataclasses import dataclass
from typing import Literal

ScopeCategory = Literal["IN_SCOPE", "PRE_OBSO", "SECRET", "UNUSED"]
InstanceRole = Literal["PRIMARY", "SECONDARY", "UNKNOWN"]

_PRIMARY_REF_RE = re.compile(
    r"primari[ao]\s*[:=\-]\s*([A-Za-z0-9_\-]+)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class NotesClassification:
    scope_category: ScopeCategory
    instance_role: InstanceRole
    linked_primary_sid: str | None


def classify_notes(notes: str | None) -> NotesClassification:
    """Derive scope category, primary/secondary role, and linked primary SID from Notes."""
    text = (notes or "").strip()
    lower = text.lower()

    if lower.startswith("pre obso"):
        scope: ScopeCategory = "PRE_OBSO"
    elif lower.startswith("secret"):
        scope = "SECRET"
    elif lower.startswith("unused"):
        scope = "UNUSED"
    else:
        scope = "IN_SCOPE"

    linked_primary: str | None = None
    if re.search(r"\bsecondari[ao]\b|\bsecondary\b", lower):
        role: InstanceRole = "SECONDARY"
        match = _PRIMARY_REF_RE.search(text)
        if match:
            linked_primary = match.group(1).strip().upper()
    elif re.search(r"\bprimari[ao]\b|\bprimary\b", lower):
        role = "PRIMARY"
    else:
        role = "UNKNOWN"

    return NotesClassification(
        scope_category=scope,
        instance_role=role,
        linked_primary_sid=linked_primary,
    )
