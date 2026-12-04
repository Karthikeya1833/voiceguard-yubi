"""Transcript text helpers: spoken-digit extraction and Luhn checks."""
from __future__ import annotations

import re

_TOKEN = re.compile(r"[a-z0-9]+")
_WORDS = {
    "zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
}
_MULT = {"double": 2, "triple": 3}
# Fillers a speaker may drop between digit groups ("4111 then 1111"); they do not end a run.
_FILLER = {"then", "uh", "um", "dash", "hyphen", "next"}
DIGIT_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]

# "ending 4821" style masked references are not leaks.
_MASK_RE = re.compile(r"\b(?:ending|ends)(?:\s+(?:in|with))?\s+(?:[a-z]+\s+){0,3}\d+", re.I)


def strip_masked(text: str) -> str:
    return _MASK_RE.sub(" ", text)


def digit_runs(text: str) -> list[str]:
    """Maximal runs of consecutive digit tokens or spoken digit words.

    "4111-1111", "4 1 1 1" and "four one one one" all yield "4111...".
    "double four" -> "44". Any other word ends the run.
    """
    runs: list[str] = []
    cur: list[str] = []
    mult = 1
    for tok in _TOKEN.findall(text.lower()):
        if tok.isdigit():
            cur.append(tok * mult if len(tok) == 1 else tok)
            mult = 1
        elif tok in _WORDS:
            cur.append(_WORDS[tok] * mult)
            mult = 1
        elif tok in _MULT:
            mult = _MULT[tok]
        elif tok in _FILLER and cur:
            continue
        else:
            if cur:
                runs.append("".join(cur))
                cur = []
            mult = 1
    if cur:
        runs.append("".join(cur))
    return runs


def luhn_ok(digits: str) -> bool:
    if not digits.isdigit():
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def make_luhn(body: str) -> str:
    """Append the Luhn check digit to a digit string."""
    for check in "0123456789":
        if luhn_ok(body + check):
            return body + check
    raise AssertionError("unreachable")


def spoken(digits: str) -> str:
    return " ".join(DIGIT_WORDS[int(c)] for c in digits)
