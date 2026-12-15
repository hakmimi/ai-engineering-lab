"""Fake NDAs, statements and keys for topic 13's tests. No network."""

from __future__ import annotations

from ndaflow.models import Answer, Contract, Statement


def contracts(n: int = 30) -> list[Contract]:
    out = []
    for i in range(n):
        spans = [f"NDA {i} TITLE", "", *(f"nda{i} clause {j}." for j in range(2, 6 + i % 3))]
        out.append(Contract(f"doc{i:03d}", f"nda-secret-{i}.pdf", spans))
    return out


def statements() -> list[Statement]:
    return [Statement("nda-1", "Sharing with employees", "Receiving Party may share with employees."),
            Statement("nda-2", "Reverse engineering", "Receiving Party shall not reverse engineer.")]


def key_for(docs: list[str]) -> dict[str, dict[str, Answer]]:
    return {d: {"nda-1": Answer("entailment", [2]), "nda-2": Answer("not_mentioned", [])} for d in docs}
