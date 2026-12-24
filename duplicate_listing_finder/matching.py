"""Explicit attribute vetoes followed by order-independent fuzzy matching."""

import csv
import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

REQUIRED = {'id', 'seller', 'brand', 'category', 'title', 'details', 'price'}
MARKETING = (
    r'100\s*%\s*genuine|original|best price|fast delivery|'
    r'latest\s+\d{4}\s+model|(?:with\s+)?\d+\s+year\s+warranty|'
    r'bill\s*\+\s*warranty|asli product|sealed(?:\s+pack)?'
)
VARIANTS = {'pro', 'lite', 'max', 'slim', 'ultra', 'plus', 'mini'}
COLORS = (
    r'midnight black|matte black|ocean blue|sky blue|light blue|mint green|'
    r'pink gold|rose gold|black|white|blue|green|grey|silver|graphite|'
    r'lavender|pink|navy|teal|olive|maroon|indigo|red|gold'
)
STOP = {'with', 'for', 'of', 'the', 'and', 'ram', 'storage', 'size', 'certified'}


def normalize(text: str) -> str:
    text = unicodedata.normalize('NFKC', text).casefold()
    text = re.sub(MARKETING, ' ', text)
    for pattern, replacement in (
        (r'\bsmartphoen\b', 'smartphone'), (r'\bearbudss\b', 'earbuds'),
        (r'\bbotle\b', 'bottle'), (r'\bshoe\b', 'shoes'),
        (r'\bgray\b', 'grey'), (r'\brenewed\b', 'refurbished'),
        (r'(\d+(?:\.\d+)?)\s*(?:watts?|w)\b', r'\1w'),
        (r'(\d+(?:\.\d+)?)\s*(gb|mah|mm|ml)\b', r'\1\2'),
    ):
        text = re.sub(pattern, replacement, text)
    text = re.sub(r'(\d+(?:\.\d+)?)\s*(?:litres?|liters?|l)\b',
                  lambda m: f'{float(m[1]) * 1000:g}ml', text)
    # Keep decimals in specs; punctuation otherwise separates words.
    text = re.sub(r'[^\w.]+', ' ', text)
    text = re.sub(r'(?<!\d)\.|\.(?!\d)', ' ', text)
    return ' '.join(text.split())


@dataclass
class Listing:
    id: str
    brand: str
    category: str
    text: str
    identity: frozenset[str]
    attrs: dict[str, frozenset[str]]


def prepare(row: dict[str, str]) -> Listing:
    brand = normalize(row['brand'])
    text = normalize(row['title'] + ' ' + row['details'])
    # A repeated trailing 'a' in a title brand is a common seller typo.
    if brand:
        text = re.sub(r'\b' + re.escape(brand) + r'a?\b', ' ', text)
    attrs = {}

    def extract(name: str, pattern: str) -> None:
        nonlocal text
        values = re.findall(pattern, text)
        if values:
            attrs[name] = frozenset(values)
        text = re.sub(pattern, ' ', text)

    extract('pack', r'\b(?:pack of|combo set of|set of)\s+(\d+)\b')
    extract('condition', r'\b(refurbished|used|new|open box)\b')
    extract('color', r'\b(' + COLORS + r')\b')
    extract('shoe_size', r'\buk\s+(\d+(?:\.\d+)?)\b')
    extract('bed_size', r'\b(king|queen|double|single)\b')
    extract('network', r'\b([2345]g)\b')
    # Keep labelled memory roles distinct; missing RAM is not a storage conflict.
    extract('ram', r'\b(\d+)gb\s+ram\b')
    extract('storage', r'\b(\d+)gb\s+storage\b')
    memory = re.findall(r'\b(\d+)gb\b', text)
    if len(memory) == 2 and 'smartphone' in text:
        # Conventional unlabelled phone pairs are RAM + storage (smaller first).
        ram, storage = sorted(memory, key=int)
        attrs.setdefault('ram', frozenset({ram}))
        attrs.setdefault('storage', frozenset({storage}))
        text = re.sub(r'\b\d+gb\b', ' ', text)
    for unit in ('gb', 'mah', 'w', 'mm', 'ml'):
        extract(unit, rf'\b(\d+(?:\.\d+)?){unit}\b')
    extract('jars', r'\b(\d+)\s+jars?\b')
    extract('pillow_covers', r'\b(\d+)\s+pillow covers?\b')
    tokens = set(text.split()) - STOP
    variants = tokens & VARIANTS
    tokens -= VARIANTS
    # Non-unit digit tokens encode model/generation or connectivity, never fuzzy.
    models = {t for t in tokens if any(c.isdigit() for c in t)}
    if models:
        attrs['model'] = frozenset(models)
    if tokens:
        attrs['variant'] = frozenset(variants or {'base'})
    identity = frozenset(tokens)
    return Listing(row['id'], brand, normalize(row['category']),
                   ' '.join(sorted(identity)), identity, attrs)


def read_listings(path: Path) -> list[Listing]:
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle, strict=True)
        missing = REQUIRED - set(reader.fieldnames or [])
        if missing:
            raise ValueError('Missing required columns: ' + ', '.join(sorted(missing)))
        rows, seen = [], set()
        for line, row in enumerate(reader, 2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f'CSV record {line}: wrong number of fields')
            row['id'] = row['id'].strip()
            if not row['id']:
                raise ValueError(f'CSV record {line}: blank ID')
            if row['id'] in seen:
                raise ValueError(f'CSV record {line}: duplicate ID {row["id"]!r}')
            seen.add(row['id'])
            rows.append(prepare(row))
    return rows


@dataclass(frozen=True)
class Comparison:
    matches: bool
    score: float
    reason: str
    confidence: str = 'review'


def compare(a: Listing, b: Listing) -> Comparison:
    for field in ('brand', 'category'):
        x, y = getattr(a, field), getattr(b, field)
        if x and y and x != y:
            return Comparison(False, 0, f'{field} conflict')
    for key in sorted(a.attrs.keys() & b.attrs.keys()):
        if a.attrs[key] != b.attrs[key]:
            return Comparison(False, 0, f'{key} conflict')
    # Unknown is not evidence of either factory-new condition or a single pack.
    # Abstain when only one listing declares these high-risk attributes.
    for key in ('condition', 'pack'):
        if (key in a.attrs) != (key in b.attrs):
            return Comparison(False, 0, f'{key} unknown on one side')
    if not a.identity or not b.identity:
        return Comparison(False, 0, 'insufficient identity')
    overlap = len(a.identity & b.identity) / len(a.identity | b.identity)
    fuzzy = SequenceMatcher(None, a.text, b.text, autojunk=False).ratio()
    score = 0.6 * overlap + 0.4 * fuzzy
    # Require identity support as well as a high combined similarity.
    accepted = overlap >= 0.6 and score >= 0.88
    complete = a.attrs == b.attrs and bool(a.brand and b.brand and a.category and b.category)
    confidence = 'high' if score >= 0.97 and complete else 'review'
    return Comparison(accepted, score, 'identity similarity', confidence)


def group_listings(rows: list[Listing]) -> list[list[Listing]]:
    """Stable greedy complete-link groups: every pair must pass the matcher.

    IDs determine traversal and tie breaks, so shuffled input preserves membership.
    This intentionally favors precision over recall; it is not optimal clustering.
    """
    groups: list[list[Listing]] = []
    for row in sorted(rows, key=lambda item: item.id):
        choices = []
        for index, group in enumerate(groups):
            results = [compare(row, member) for member in group]
            if all(result.matches for result in results):
                choices.append((min(r.score for r in results), -index, index))
        if choices:
            groups[max(choices)[2]].append(row)
        else:
            groups.append([row])
    return groups


def group_confidence(group: list[Listing]) -> str:
    return ('high' if all(compare(a, b).confidence == 'high'
                          for a, b in combinations(group, 2)) else 'review')


def write_groups(path: Path, rows: list[Listing], groups: list[list[Listing]]) -> None:
    assignments = {row.id: f'G-{i:04d}'
                   for i, group in enumerate(groups, 1) for row in group}
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['id', 'group_id'])
        writer.writerows((row.id, assignments[row.id]) for row in rows)
