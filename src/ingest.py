"""
Run this once (or whenever knowledge_base/ changes) to (re)build the vector index.

Usage:
    python -m src.ingest
"""

from src import vector_store


def main():
    vector_store.build_index(reset=True)


if __name__ == "__main__":
    main()
