from __future__ import annotations


def fuzzy(needle: str, haystack: str) -> bool:
    """Subsequence match, case-insensitive: 'jbm' hits 'JetBrainsMono'."""
    it = iter(haystack.lower())
    return all(c in it for c in needle.lower())


def rank_matches(query: str, candidates: list[str], limit: int = 50) -> list[str]:
    """Substring matches first, fuzzy-only after, original order within each."""
    if not query:
        return candidates[:limit]
    q = query.lower()
    exact = [c for c in candidates if q in c.lower()]
    loose = [c for c in candidates if q not in c.lower() and fuzzy(q, c)]
    return (exact + loose)[:limit]
