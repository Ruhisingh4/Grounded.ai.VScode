"""Ingest every supported file in a folder into the configured database.

Usage (from the grounded-ai folder):
    python scripts/ingest_folder.py <folder> [--licences licences.csv] [--licence CC-BY-4.0] [--owner NAME]

Licence metadata is read from a CSV manifest (columns: filename,title,source_url,
owner,licence,jurisdiction). By default <folder>/licences.csv is used if present;
files not listed in it get the --licence / --owner / --jurisdiction defaults.
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from grounded.ingestion.loaders import SUPPORTED_EXTENSIONS, load_licences  # noqa: E402
from grounded.ingestion.pipeline import ingest_file  # noqa: E402
from grounded.ingestion.provenance import Provenance  # noqa: E402
from grounded.models.db import init_db, new_session  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("folder", type=Path)
    parser.add_argument("--licences", type=Path, help="CSV manifest (default: <folder>/licences.csv)")
    parser.add_argument("--licence", default="Unknown", help="licence for files not in the manifest")
    parser.add_argument("--owner", default="")
    parser.add_argument("--jurisdiction", default="US", choices=["US", "IN"])
    args = parser.parse_args()

    if not args.folder.is_dir():
        parser.error(f"{args.folder} is not a directory")
    manifest_path = args.licences or args.folder / "licences.csv"
    manifest = load_licences(manifest_path) if manifest_path.exists() else {}

    init_db()
    added = failed = 0
    with new_session() as session:
        for path in sorted(args.folder.iterdir()):
            if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue
            row = manifest.get(path.name) or {
                "title": path.stem.replace("_", " "),
                "owner": args.owner,
                "licence": args.licence,
                "jurisdiction": args.jurisdiction,
            }
            try:
                doc = ingest_file(session, path.name, path.read_bytes(), Provenance.from_mapping(row))
                print(f"  + {doc.title}  [{doc.licence}]  {doc.chunk_count} chunks")
                added += 1
            except ValueError as exc:
                session.rollback()
                print(f"  ! {path.name}: {exc}")
                failed += 1
    print(f"Done: {added} ingested, {failed} failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
