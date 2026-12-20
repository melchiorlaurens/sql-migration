"""Banc d'essai des requêtes R1–R7 et W1–W2 (PostgreSQL, MongoDB, Neo4j).

Usage :
    uv run python benchmark.py
"""

import csv
import json
import os
from pathlib import Path
from statistics import median
import time

import matplotlib.pyplot as plt
from neo4j import GraphDatabase
import psycopg
from psycopg.rows import dict_row
from pymongo import MongoClient

from queries import mongo as mongo_queries

PG_DSN = os.getenv("PG_DSN", "postgresql://postgres:ergast@localhost:5432/ergast")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "ergast")
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_DB = os.getenv("NEO4J_DB", "neo4j")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASS = os.getenv("NEO4J_PASS", "ergast123")

RUNS = int(os.getenv("RUNS", "10"))

BASE_DIR = Path(__file__).parent
POSTGRES_DIR = BASE_DIR / "queries" / "postgres"
NEO4J_DIR = BASE_DIR / "queries" / "neo4j"
RESULTS_DIR = BASE_DIR / "results"
SAMPLES_DIR = RESULTS_DIR / "samples"

DATABASES = ("postgres", "mongo", "neo4j")
QUERIES = ("r1", "r2", "r3", "r4", "r5", "r6", "r7", "w1_insert", "w2")
RESET = {"w1_insert": "w1_delete", "w2": "w2_reset"}

COLORS = {
    "postgres": "#0079c9",
    "mongo": "#00C28B",
    "neo4j": "#E97C1D",
}




def load_queries(directory, extension):
    all_names = list(QUERIES) + list(RESET.values())
    return {
        name: (directory / f"{name}.{extension}").read_text().strip().rstrip(";")
        for name in all_names
    }


def exec_query(database, query, clients, sql_queries, cypher_queries):
    if database == "postgres":
        cursor = clients["postgres"].execute(sql_queries[query])
        if cursor.description is None: #vaut None quand la requête ne renvoie pas de colonnes
            clients["postgres"].commit()
            return None
        return cursor.fetchall()

    if database == "mongo":
        return getattr(mongo_queries, query)(clients["mongo"])

    if database == "neo4j":
        result = clients["neo4j"].run(cypher_queries[query])
        return [record.data() for record in result]


def save_sample(query, database, sample):
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    if database == "mongo":
        path = SAMPLES_DIR / f"{query}_mongo.json"
        with path.open("w", encoding="utf-8") as file:
            json.dump(sample, file, indent=2, ensure_ascii=False, default=str)
        return

    if not sample:
        return
    path = SAMPLES_DIR / f"{query}_{database}.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=sample[0].keys())
        writer.writeheader()
        writer.writerows(sample)


def measure(database, query, clients, sql_queries, cypher_queries):
    if query in RESET:
        exec_query(database, RESET[query], clients, sql_queries, cypher_queries)

    sample = exec_query(database, query, clients, sql_queries, cypher_queries)
    if query in RESET:
        exec_query(database, RESET[query], clients, sql_queries, cypher_queries)
    if sample is not None:
        save_sample(query, database, sample)

    times = []
    for _ in range(RUNS):
        start = time.perf_counter()
        exec_query(database, query, clients, sql_queries, cypher_queries)
        times.append((time.perf_counter() - start) * 1000)
        if query in RESET:
            exec_query(database, RESET[query], clients, sql_queries, cypher_queries)
    return times


def save_timings_csv(timings):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / "timings.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["query", "database", "median_ms", "min_ms", "max_ms"])
        for query in QUERIES:
            for database in DATABASES:
                query_times = timings[query][database]
                writer.writerow([
                    query,
                    database,
                    f"{median(query_times):.3f}",
                    f"{min(query_times):.3f}",
                    f"{max(query_times):.3f}",
                ])


def plot_timings(timings):
    labels = [query.replace("_insert", "").upper() for query in QUERIES]
    x_positions = list(range(len(QUERIES)))
    bar_width = 0.25

    figure, chart = plt.subplots(figsize=(10, 5))
    for bar_index, database in enumerate(DATABASES):
        medians = [median(timings[query][database]) for query in QUERIES]
        positions = [position + (bar_index - 1) * bar_width for position in x_positions]
        chart.bar(positions, medians, bar_width, label=database, color=COLORS[database])

    
    chart.set_xticks(x_positions)
    chart.set_xticklabels(labels)
    chart.set_yscale("log")
    chart.set_ylabel("Temps médian (ms, échelle log)")
    chart.set_title(f"Benchmark SQL vs NoSQL (médiane sur {RUNS} essais)")
    chart.grid(axis="y", linestyle="--", alpha=0.4)
    chart.legend()
    figure.tight_layout()
    figure.savefig(RESULTS_DIR / "benchmark.png", dpi=150)


def main():
    sql_queries = load_queries(POSTGRES_DIR, "sql")
    cypher_queries = load_queries(NEO4J_DIR, "cypher")
    timings = {query: {} for query in QUERIES}

    with (
        psycopg.connect(PG_DSN, row_factory=dict_row) as postgres_conn,
        MongoClient(MONGO_URI) as mongo_client,
        GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS)) as neo4j_driver,
        neo4j_driver.session(database=NEO4J_DB) as neo4j_session,
    ):
        clients = {
            "postgres": postgres_conn,
            "mongo": mongo_client[MONGO_DB],
            "neo4j": neo4j_session,
        }

        print(f"Temps médian en ms ({RUNS} essais)")
        for query in QUERIES:
            for database in DATABASES:
                timings[query][database] = measure(
                    database, query, clients, sql_queries, cypher_queries
                )
            postgres_ms = median(timings[query]["postgres"])
            mongo_ms = median(timings[query]["mongo"])
            neo4j_ms = median(timings[query]["neo4j"])
            print(f"{query}: PostgreSQL={postgres_ms:.2f} ms, MongoDB={mongo_ms:.2f} ms, Neo4j={neo4j_ms:.2f} ms")

    save_timings_csv(timings)
    plot_timings(timings)
    print(f"\nRésultats enregistrés dans {RESULTS_DIR}/")


if __name__ == "__main__":
    main()
