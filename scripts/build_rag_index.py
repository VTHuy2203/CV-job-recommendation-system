# -*- coding: utf-8 -*-
"""Build the local JD RAG index from processed job data or Excel sources."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.rag_store import JsonRagStore, job_document_from_clean_job, job_document_from_info


def load_documents_from_jobs_clean(path: Path) -> list[dict]:
    jobs = json.loads(path.read_text(encoding="utf-8"))
    return [job_document_from_clean_job(job) for job in jobs]


def load_documents_from_excel() -> list[dict]:
    import networkx as nx

    from kg.job_builder import build_job_nodes
    from kg.graph_init import init_rdf_graph
    from utils.data_loader import load_job_database

    _, df, _ = load_job_database(ROOT)
    rdf, ex_ns = init_rdf_graph()
    G = nx.DiGraph()
    job_info = {}
    build_job_nodes(G, df, job_info, rdf=rdf, ex_ns=ex_ns)
    return [job_document_from_info(node_id, info) for node_id, info in job_info.items()]


def main() -> None:
    parser = argparse.ArgumentParser(description="Build local RAG index for JD retrieval.")
    parser.add_argument("--source", default=str(ROOT / "data" / "processed" / "jobs_clean.json"))
    parser.add_argument("--out", default=None, help="Optional index output path.")
    parser.add_argument("--from-excel", action="store_true", help="Build from configured Excel sources instead of jobs_clean.json.")
    args = parser.parse_args()

    if args.from_excel:
        documents = load_documents_from_excel()
    else:
        source_path = Path(args.source)
        if not source_path.exists():
            print(f"Source not found: {source_path}. Falling back to Excel sources.")
            documents = load_documents_from_excel()
        else:
            documents = load_documents_from_jobs_clean(source_path)

    store = JsonRagStore(index_path=args.out)
    info = store.build(documents)
    print(json.dumps({
        "success": True,
        "index_path": str(store.index_path),
        "count": info.get("count"),
        "provider": info.get("provider"),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
