from typing import List, Dict
from datetime import datetime

class ComplianceReport:
    """
    A class to generate compliance reports based on the usage of documents and chunks.
    """

    def __init__(self):
        self.reports: List[Dict] = []

    def add_report(self, document_title: str, owner: str, license: str, usage_count: int, created_at: datetime):
        """
        Add a new compliance report entry.

        Args:
            document_title (str): The title of the document.
            owner (str): The owner of the document.
            license (str): The license under which the document is published.
            usage_count (int): The number of times the document has been used.
            created_at (datetime): The timestamp when the report was created.
        """
        report_entry = {
            "document_title": document_title,
            "owner": owner,
            "license": license,
            "usage_count": usage_count,
            "created_at": created_at.isoformat()
        }
        self.reports.append(report_entry)

    def generate_report(self) -> List[Dict]:
        """
        Generate the compliance report.

        Returns:
            List[Dict]: A list of compliance report entries.
        """
        return self.reports

    def clear_reports(self):
        """
        Clear all compliance reports.
        """
        self.reports.clear()