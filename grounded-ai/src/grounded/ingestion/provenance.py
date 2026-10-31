from typing import Dict, Any
from datetime import datetime

class Provenance:
    def __init__(self, title: str, source_url: str, owner: str, licence: str, jurisdiction: str, ingested_at: datetime):
        """
        Initializes a Provenance object to store document provenance information.

        :param title: The title of the document.
        :param source_url: The URL where the document can be accessed.
        :param owner: The owner of the document.
        :param licence: The license under which the document is published.
        :param jurisdiction: The jurisdiction applicable to the document.
        :param ingested_at: The timestamp when the document was ingested.
        """
        self.title = title
        self.source_url = source_url
        self.owner = owner
        self.licence = licence
        self.jurisdiction = jurisdiction
        self.ingested_at = ingested_at

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts the Provenance object to a dictionary representation.

        :return: A dictionary containing the provenance information.
        """
        return {
            "title": self.title,
            "source_url": self.source_url,
            "owner": self.owner,
            "licence": self.licence,
            "jurisdiction": self.jurisdiction,
            "ingested_at": self.ingested_at.isoformat()
        }