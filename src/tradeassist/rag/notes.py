"""Synthetic research notes that belong to one tenant: each firm's house view on the companies it covers.

Filings are public and shared; these notes are a firm's own content, and a search for one firm must
never return another firm's notes. They are generated from templates, so they carry no real views.
"""

from __future__ import annotations

import random

from tradeassist.rag.chunk import Chunk

FIRM_NAMES = {"northbrook": "Northbrook Securities", "harbor": "Harbor Advisory"}
STANCES = ["overweight", "equal weight", "underweight"]
THEMES = [
    "margin recovery as input costs ease",
    "capital returns through buybacks",
    "exposure to a slowing consumer",
    "pricing power in a concentrated market",
    "balance sheet strength going into a downturn",
    "execution risk on a large restructuring",
]


def tenant_notes(tenant: str, companies: list[str], seed: int) -> list[Chunk]:
    rng = random.Random(f"{tenant}-{seed}")
    firm = FIRM_NAMES.get(tenant, tenant.title())
    notes = []
    for company in companies:
        stance = rng.choice(STANCES)
        theme, risk = rng.sample(THEMES, 2)
        horizon = rng.choice(["six months", "twelve months", "two years"])
        text = (
            f"{firm} house view on {company}: {stance}. Our thesis rests on {theme}. "
            f"The main risk we watch is {risk}. We review this view every quarter; horizon {horizon}. "
            f"For clients of {firm} only."
        )
        slug = company.replace(" ", "_")
        notes.append(Chunk(f"{tenant}:note:{slug}", f"{tenant}_notes_{slug}", tenant, 0, 0, text))
    return notes
