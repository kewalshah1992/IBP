"""Entity resolution: match records that describe the same supplier or customer across systems.

Every match carries a method and a confidence. Matches at or above the
auto-merge threshold (the POL-MDM policy in the Vera app, 0.97) are applied
automatically; matches below it go to a review queue, and a data steward's
decision (spec/steward_decisions.yaml) approves or rejects them. Approved
decisions are kept and reapplied on every run.

Methods, strongest first:
  xref          a cross-reference field one system already holds (CRM ID in the ERP, ERP number in the CRM)
  tax_id        same tax ID (vendor records, business registry)
  name_exact    same name after normalization (case, punctuation, '&'/'and', legal suffixes)
  name_compact  same name with spaces removed ('AquaPump' vs 'Aqua Pump')
  name_subset   every word of the typed name appears in exactly one longer master name ('Harness Works' -> 'Harness Works de Mexico')
  abbreviation  each word is a prefix of the candidate's word ('HOMESTEAD DEPOT SO' -> 'Homestead Depot - Southeast')
  fuzzy         similar spelling (rapidfuzz WRatio), single best candidate
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from rapidfuzz import fuzz

LEGAL_WORDS = {"ltd", "limited", "inc", "incorporated", "co", "corp", "corporation", "company", "llc", "sa", "de", "cv",
               "gmbh", "srl", "kk", "jsc", "pvt", "spa", "plc", "the", "of"}
CHANNEL_WORDS = {"online", "marketplace"}  # e-commerce names are often typed without these
CONFIDENCE = {"xref": 1.0, "tax_id": 1.0, "steward": 1.0, "name_exact": 0.99, "name_compact": 0.98,
              "name_subset": 0.97, "abbreviation": 0.95, "fuzzy": 0.90}


def normalize(name: str | None, extra_noise: set[str] = frozenset()) -> str:
    if not name:
        return ""
    s = name.lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    words = [w for w in s.split() if len(w) > 1 and w not in LEGAL_WORDS and w not in extra_noise]
    return " ".join(words)


@dataclass
class Match:
    master_id: str | None
    method: str | None
    confidence: float
    candidate_name: str | None = None


def best_match(query: str, candidates: dict[str, list[str]], noise: set[str] = frozenset()) -> Match:
    """Match a name against candidates {master_id: [names]}; returns the strongest unambiguous match."""
    q = normalize(query, noise)
    if not q:
        return Match(None, None, 0.0)
    cands = {mid: [normalize(n, noise) for n in names if n] for mid, names in candidates.items()}

    def unique(hits: set[str], method: str) -> Match | None:
        if len(hits) == 1:
            mid = next(iter(hits))
            return Match(mid, method, CONFIDENCE[method], candidates[mid][0])
        return None

    for method, test in (
        ("name_exact", lambda n: n == q),
        ("name_compact", lambda n: n.replace(" ", "") == q.replace(" ", "")),
        ("name_subset", lambda n: set(q.split()) < set(n.split())),  # the typed name is a shortened master name
        ("abbreviation", lambda n: _abbreviates(q, n)),
    ):
        m = unique({mid for mid, ns in cands.items() if any(test(n) for n in ns if n)}, method)
        if m:
            return m
    scored = sorted(((max((fuzz.WRatio(q, n) for n in ns if n), default=0), mid) for mid, ns in cands.items()), reverse=True)
    if scored and scored[0][0] >= 92 and (len(scored) == 1 or scored[1][0] < scored[0][0] - 3):
        mid = scored[0][1]
        return Match(mid, "fuzzy", CONFIDENCE["fuzzy"], candidates[mid][0])
    return Match(None, None, 0.0)


def _abbreviates(q: str, n: str) -> bool:
    qw, nw = q.split(), n.split()
    return len(qw) == len(nw) and q != n and all(b.startswith(a) for a, b in zip(qw, nw))
