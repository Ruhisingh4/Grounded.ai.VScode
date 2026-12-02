"""Jurisdiction policies: which licences may be used, and how much may be quoted.

US (fair use, 17 U.S.C. s.107) is a flexible, open-ended test, so every licence
may be retrieved and quotes up to 25 words are allowed.

India (fair dealing, Copyright Act 1957 s.52) is an enumerated, narrower
exception, so documents with unknown or proprietary licences are excluded and
quotes are capped at 15 words.
"""

from typing import Dict, FrozenSet, Iterable, List


class JurisdictionPolicy:
    QUOTE_LIMITS: Dict[str, int] = {"US": 25, "IN": 15}
    BLOCKED_LICENCES: Dict[str, FrozenSet[str]] = {
        "US": frozenset(),
        "IN": frozenset({"unknown", "proprietary", "all rights reserved", ""}),
    }

    def __init__(self, jurisdiction: str):
        code = (jurisdiction or "").strip().upper()
        if code not in self.QUOTE_LIMITS:
            raise ValueError(
                f"Unsupported jurisdiction '{jurisdiction}'. Use one of {sorted(self.QUOTE_LIMITS)}"
            )
        self.jurisdiction = code

    def is_licence_allowed(self, licence: str) -> bool:
        return (licence or "").strip().lower() not in self.BLOCKED_LICENCES[self.jurisdiction]

    # Backwards-compatible spelling
    is_license_allowed = is_licence_allowed

    @property
    def quote_limit(self) -> int:
        return self.QUOTE_LIMITS[self.jurisdiction]

    def get_quote_limit(self) -> int:
        return self.quote_limit


def filter_chunks_by_policy(chunks: Iterable[dict], policy: JurisdictionPolicy) -> List[dict]:
    return [c for c in chunks if policy.is_licence_allowed(c.get("licence", ""))]
