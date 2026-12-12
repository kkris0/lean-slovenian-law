#!/usr/bin/env python3
"""Parser for Slovenian consolidated legal texts (NPB) from PISRS.

Extracts Layer 1 structural primitives from raw HTML or plain text:
- Articles (`člen`, including `15.a člen`, `15.č člen`) and repealed markers (`(črtan)`).
- Subdivisions (`odstavek`, `točka`).
- Locally defined terms (`»izraz« pomeni ...` / `"izraz" je ...`).
- Internal cross-references across Slovenian grammatical cases (skloni) and
  relative references (`prejšnji člen`, `naslednji člen`, `ta člen`).
- External references to other Slovenian laws (acronyms such as `ZDR-1`, `KZ-1`, `OZ`).

Uses only the Python standard library so it runs anywhere with zero setup.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field, asdict
from html.parser import HTMLParser
from typing import Dict, List, Optional, Sequence, Set, Tuple


# Well-known Slovenian statutory acronyms that do not carry a `-N` suffix.
KNOWN_UNNUMBERED_ACRONYMS: Set[str] = {
    "URS",    # Ustava Republike Slovenije
    "OZ",     # Obligacijski zakonik
    "ZUP",    # Zakon o splošnem upravnem postopku
    "ZPP",    # Zakon o pravdnem postopku
    "ZKP",    # Zakon o kazenskem postopku
    "ZIZ",    # Zakon o izvršbi in zavarovanju
    "ZDIJZ",  # Zakon o dostopu do informacij javnega značaja
    "ZZR",    # Zakon o zakonski zvezi in družinskih razmerjih (hist.)
    "DZ",     # Družinski zakonik
    "SPZ",    # Stvarnopravni zakonik
    "ZD",     # Zakon o dedovanju
    "ZNP",    # Zakon o nepravdnem postopku
    "ZFPPIPP",# Zakon o finančnem poslovanju, postopkih zaradi insolventnosti...
    "ZJN",    # Zakon o javnem naročanju
    "ZOR",    # Zakon o obligacijskih razmerjih (hist.)
}

# Block HTML tags that should emit a line break when converting HTML -> text.
_BLOCK_TAGS = {
    "p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
    "section", "article", "header", "footer", "blockquote", "hr",
}


class _HTMLTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._parts: List[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t in ("script", "style"):
            self._skip_depth += 1
        elif t in _BLOCK_TAGS:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style") and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t in _BLOCK_TAGS:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self._parts.append(data)

    def get_text(self) -> str:
        raw = html.unescape("".join(self._parts))
        raw = raw.replace("\xa0", " ").replace("\r\n", "\n").replace("\r", "\n")
        lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in raw.split("\n")]
        return "\n".join(ln for ln in lines if ln).strip()


def html_to_text(raw: str) -> str:
    """Convert PISRS HTML (or plain text) into clean normalized lines."""
    if "<" in raw and ">" in raw:
        extractor = _HTMLTextExtractor()
        extractor.feed(raw)
        extractor.close()
        return extractor.get_text()
    text = raw.replace("\xa0", " ").replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(re.sub(r"[ \t]+", " ", ln).strip() for ln in text.split("\n")).strip()


def normalize_article_label(raw_label: str) -> str:
    """Normalize '15. a' or '15.' or '15.a' -> '15.a' / '15'."""
    s = re.sub(r"\s+", "", raw_label.strip().lower())
    s = s.rstrip(".")
    return s


# Matches a standalone Slovenian article heading line:
#   "1. člen"
#   "15.a člen"
#   "15. a člen (opredelitev pojmov)"
#   "12. člen (črtan)"
_ARTICLE_HEADER_RE = re.compile(
    r"^(?P<num>\d+(?:\.\s*[a-zčšž]{1,2})?)\.?\s*člen(?:\s*\((?P<note>[^)]*)\))?\s*$",
    re.IGNORECASE,
)

# Repealed markers inside heading note or entire article body.
_REPEALED_RE = re.compile(
    r"^(?:\(\s*)?(?:črtan|črtana|črtano|prenehal[ao]?\s+veljati|razveljavljen[ao]?)"
    r"(?:\s*\))?\.?$",
    re.IGNORECASE,
)

# Subdivisions inside an article body.
_ODSTAVEK_RE = re.compile(r"^\((\d+)\)\s+")
_TOCKA_NUM_RE = re.compile(r"^(\d+\.)\s+")
_TOCKA_ALPHA_RE = re.compile(r"^([a-zčšž]\))\s+")

# Quoted local definitions: »delavec« pomeni ..., "delodajalec" je ...
_DEF_RE = re.compile(
    r"[»„\"]([^»“\"„]{2,60})[«“\"]\s+(?:pomeni|pomenijo|je|so|označuje)\b",
    re.IGNORECASE,
)

# Statutory acronym forms: e.g. ZDR-1, KZ-1, ZDoh-2, ZDDV-1, ZGD-1K, ZDavP-2
_NUMBERED_ACRONYM_RE = re.compile(
    r"\b([A-ZČŠŽ][A-ZČŠŽa-zčšž]{1,10}-\d+[A-ZČŠŽ]?)\b"
)

# External law cue immediately following a `člen` citation, e.g.:
#   "12. člena ZGD-1", "12. člena Zakona o ...", "12. člena Ustave", "12. člena Kazenskega zakonika"
_EXTERNAL_FOLLOW_RE = re.compile(
    r"^\s*(?:"
    r"[A-ZČŠŽ][A-ZČŠŽa-zčšž]{1,10}-\d+[A-ZČŠŽ]?\b"
    r"|(?:" + "|".join(sorted(KNOWN_UNNUMBERED_ACRONYMS)) + r")\b"
    r"|(?:Zakona|Zakonika|Ustave|Uredbe|Pravilnika|Kazenskega\s+zakonika|Obligacijskega\s+zakonika|Družinskega\s+zakonika|Stvarnopravnega\s+zakonika)\b"
    r")",
)

# Explicit numeric article citation in prose across Slovenian grammatical cases:
#   "12. člena", "12. členu", "12. členom", "15.a člena", "12. in 13. člena",
#   "12., 13. in 14. člena"
# Note: letter suffix with a space ("15. a") is only matched for a single letter
# followed by `člen` or list separator so "1. in 2. člena" never merges "1. in".
_ARTICLE_NUM_TOKEN = (
    r"\d+(?:"
    r"\.[a-zčšž]{1,2}\b"
    r"|\.\s+[a-zčšž]\b(?=\s*(?:člen|,|\bin\b|\bter\b|\bali\b))"
    r"|\."
    r")?"
)
_EXPLICIT_REF_RE = re.compile(
    rf"(?<!\d)(?P<nums>{_ARTICLE_NUM_TOKEN}"
    rf"(?:\s*(?:,|in|ter|ali)\s*{_ARTICLE_NUM_TOKEN})*)"
    rf"\s+člen(?:a|u|om|i|ov|ih|oma|ema)?\b",
    re.IGNORECASE,
)

# Relative article references:
_PREV_REF_RE = re.compile(r"\bprejšnj(?:i|ega|em|emu|im)\s+člen(?:a|u|om)?\b", re.IGNORECASE)
_NEXT_REF_RE = re.compile(r"\bnaslednj(?:i|ega|em|emu|im)\s+člen(?:a|u|om)?\b", re.IGNORECASE)
_THIS_REF_RE = re.compile(r"\b(?:ta|tega|tem|temu|tem)\s+člen(?:a|u|om)?\b", re.IGNORECASE)

# Strip base amendment letter suffix from acronyms when canonicalizing
# e.g. ZDR-1A -> ZDR-1 (amending novel vs consolidated base act).
_AMENDMENT_SUFFIX_RE = re.compile(r"^([A-ZČŠŽ][A-ZČŠŽa-zčšž]{1,10}-\d+)[A-ZČŠŽ]$")


@dataclass
class ParsedArticle:
    ctx: str
    label: str
    repealed: bool
    subs: List[str] = field(default_factory=list)
    body: str = ""


@dataclass
class ParsedAct:
    sop: str
    acronym: str
    title: str
    articles: List[ParsedArticle] = field(default_factory=list)
    defs: List[str] = field(default_factory=list)
    internal_refs: List[Tuple[str, str]] = field(default_factory=list)
    external_refs: List[Tuple[str, str]] = field(default_factory=list)
    def_refs: List[Tuple[str, str]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def canonical_acronym(acr: str) -> str:
    """Normalize amending act acronyms like ZDR-1A -> ZDR-1."""
    m = _AMENDMENT_SUFFIX_RE.match(acr)
    return m.group(1) if m else acr


def _is_article_header(line: str) -> Optional[Tuple[str, Optional[str]]]:
    m = _ARTICLE_HEADER_RE.match(line)
    if not m:
        return None
    raw_num = m.group("num")
    # Guard: bare integers without a dot like "12 člen" aren't valid Slovenian headers,
    # whereas "12. člen" and "12.a člen" are.
    if "." not in line.split("člen")[0] and "." not in line.split("ČLEN")[0]:
        return None
    return normalize_article_label(raw_num), m.group("note")


def _extract_article_refs(
    body: str,
    site: str,
    prev_label: Optional[str],
    curr_label: str,
    next_label: Optional[str],
) -> List[Tuple[str, str]]:
    refs: List[Tuple[str, str]] = []

    # 1. Explicit numeric citations ("12. člena", "12. in 15.a člena")
    for m in _EXPLICIT_REF_RE.finditer(body):
        tail = body[m.end():m.end() + 80]
        if _EXTERNAL_FOLLOW_RE.match(tail):
            continue
        nums_chunk = m.group("nums")
        for num_m in re.finditer(_ARTICLE_NUM_TOKEN, nums_chunk):
            lbl = normalize_article_label(num_m.group(0))
            if lbl:
                refs.append((site, lbl))

    # 2. Relative citations ("prejšnjega člena", "naslednjega člena", "tega člena")
    for _ in _PREV_REF_RE.finditer(body):
        refs.append((site, prev_label if prev_label is not None else "<missing:prev>"))
    for _ in _NEXT_REF_RE.finditer(body):
        refs.append((site, next_label if next_label is not None else "<missing:next>"))
    for _ in _THIS_REF_RE.finditer(body):
        refs.append((site, curr_label))

    return refs


def _extract_external_acronyms(body: str, self_acronym: str, site: str) -> List[Tuple[str, str]]:
    refs: List[Tuple[str, str]] = []
    self_canon = canonical_acronym(self_acronym) if self_acronym else ""

    for m in _NUMBERED_ACRONYM_RE.finditer(body):
        acr = canonical_acronym(m.group(1))
        if acr != self_canon:
            refs.append((site, acr))

    for acr in sorted(KNOWN_UNNUMBERED_ACRONYMS):
        if acr == self_canon:
            continue
        if re.search(rf"\b{re.escape(acr)}\b", body):
            refs.append((site, acr))

    return refs


def parse_slovenian_act(
    raw_content: str,
    *,
    sop: str,
    acronym: str,
    title: str,
) -> ParsedAct:
    """Parse raw HTML or plain text of one Slovenian legal act into Layer 1 data."""
    text = html_to_text(raw_content)
    lines = text.split("\n")

    raw_articles: List[Tuple[str, Optional[str], List[str]]] = []
    current_label: Optional[str] = None
    current_note: Optional[str] = None
    current_lines: List[str] = []

    for line in lines:
        hdr = _is_article_header(line)
        if hdr is not None:
            if current_label is not None:
                raw_articles.append((current_label, current_note, current_lines))
            current_label, current_note = hdr
            current_lines = []
        elif current_label is not None:
            current_lines.append(line)

    if current_label is not None:
        raw_articles.append((current_label, current_note, current_lines))

    articles: List[ParsedArticle] = []
    defs_seen: List[str] = []
    defs_set: Set[str] = set()

    for lbl, note, body_lines in raw_articles:
        body = "\n".join(body_lines).strip()
        # Clean out inline marginal notes like [ZDR-1A] when checking if repealed
        body_no_brackets = re.sub(r"\[[^\]]*\]", "", body).strip()
        is_repealed = bool(
            (note and _REPEALED_RE.match(note.strip()))
            or (body_no_brackets and _REPEALED_RE.match(body_no_brackets))
        )

        subs: List[str] = []
        if not is_repealed:
            for ln in body_lines:
                m_o = _ODSTAVEK_RE.match(ln)
                if m_o:
                    subs.append(f"odst:({m_o.group(1)})")
                    continue
                m_tn = _TOCKA_NUM_RE.match(ln)
                if m_tn:
                    subs.append(f"tocka:{m_tn.group(1)}")
                    continue
                m_ta = _TOCKA_ALPHA_RE.match(ln)
                if m_ta:
                    subs.append(f"tocka:{m_ta.group(1)}")

            for dm in _DEF_RE.finditer(body):
                term = dm.group(1).strip()
                if term and term not in defs_set:
                    defs_set.add(term)
                    defs_seen.append(term)
                    subs.append(f"def:{term}")

        articles.append(
            ParsedArticle(
                ctx="body",
                label=lbl,
                repealed=is_repealed,
                subs=subs,
                body=body,
            )
        )

    internal_refs: List[Tuple[str, str]] = []
    external_refs: List[Tuple[str, str]] = []
    def_refs: List[Tuple[str, str]] = []

    for idx, art in enumerate(articles):
        if art.repealed:
            continue
        site = f"{art.ctx}:{art.label}"
        prev_lbl = articles[idx - 1].label if idx > 0 else None
        next_lbl = articles[idx + 1].label if idx + 1 < len(articles) else None

        internal_refs.extend(
            _extract_article_refs(art.body, site, prev_lbl, art.label, next_lbl)
        )
        external_refs.extend(
            _extract_external_acronyms(art.body, acronym, site)
        )

    return ParsedAct(
        sop=sop,
        acronym=acronym,
        title=title,
        articles=articles,
        defs=defs_seen,
        internal_refs=internal_refs,
        external_refs=external_refs,
        def_refs=def_refs,
    )
