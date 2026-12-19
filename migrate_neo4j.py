"""Migration PostgreSQL -> CSV -> Neo4j (script minimal).

Usage :
  uv run python migrate_neo4j.py
  OUT_DIR=/tmp/neo4j_import/f1 uv run python migrate_neo4j.py
"""

import os
from pathlib import Path
import subprocess
import time

import export_neo4j_csv

NEO4J_CONTAINER = os.getenv("NEO4J_CONTAINER", "neo4j-ergast")
NEO4J_DB = os.getenv("NEO4J_DB", "neo4j")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASS = os.getenv("NEO4J_PASS", "ergast123")
CYPHER_FILE = Path(__file__).parent / "import_neo4j.cypher"


def main() -> None:
    t0 = time.perf_counter()
    export_neo4j_csv.main()
    t1 = time.perf_counter()

    with CYPHER_FILE.open("rb") as f:
        subprocess.run(
            [
                "docker", "exec", "-i", NEO4J_CONTAINER, "cypher-shell",
                "-d", NEO4J_DB, "-u", NEO4J_USER, "-p", NEO4J_PASS,
            ],
            stdin=f,
            check=True,
        )
    t2 = time.perf_counter()

    print("\n=== Temps de migration Neo4j (ETL) ===")
    print(f"  Export CSV (PostgreSQL)        : {t1 - t0:.2f} s")
    print(f"  Import + index Cypher (Neo4j)  : {t2 - t1:.2f} s")
    print(f"  Total                          : {t2 - t0:.2f} s")


if __name__ == "__main__":
    main()
