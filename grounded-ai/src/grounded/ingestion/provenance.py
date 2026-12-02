"""Provenance metadata that must accompany every ingested document."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

VALID_JURISDICTIONS = {"US", "IN"}


@dataclass
class Provenance:
    title: str
    source_url: str = ""
    owner: str = ""
    licence: str = "Unknown"
    jurisdiction: str = "US"

    def __post_init__(self) -> None:
        self.title = (self.title or "").strip()
        if not self.title:
            raise ValueError("A document title is required")
        self.source_url = (self.source_url or "").strip()
        self.owner = (self.owner or "").strip()
        self.licence = (self.licence or "").strip() or "Unknown"
        self.jurisdiction = (self.jurisdiction or "US").strip().upper()
        if self.jurisdiction not in VALID_JURISDICTIONS:
            raise ValueError(f"Jurisdiction must be one of {sorted(VALID_JURISDICTIONS)}")

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "Provenance":
        return cls(
            title=data.get("title", ""),
            source_url=data.get("source_url", ""),
            owner=data.get("owner", ""),
            licence=data.get("licence") or data.get("license") or "Unknown",
            jurisdiction=data.get("jurisdiction", "US"),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
