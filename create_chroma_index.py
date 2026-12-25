"""Rebuild the local verse index: run "python create_chroma_index.py".

The server builds the index automatically on first start; run this after
editing gita.csv to refresh it.
"""

import logging

from gita_gpt.config import load_settings
from gita_gpt.index import build_index, open_collection
from gita_gpt.verses import load_verses

logger = logging.getLogger("create_chroma_index")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    settings = load_settings()
    verses = load_verses(settings.data_path)
    count = build_index(open_collection(settings), verses)
    logger.info("Indexed %d verses into %s", count, settings.chroma_path)


if __name__ == "__main__":
    main()
