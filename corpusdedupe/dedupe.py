'''Near-duplicate paragraph detection using shingle hashes.'''

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

_WORD_RE = re.compile(r'[a-z0-9\x27]+')
_PARAGRAPH_RE = re.compile(r'\n\s*\n')


def normalize_text(text: str) -> str:
    return ' '.join(text.lower().split())


def tokenize(text: str) -> list[str]:
    return _WORD_RE.findall(normalize_text(text))


def shingle_hashes(tokens: Sequence[str], size: int) -> tuple[str, ...]:
    if size < 1:
        raise ValueError('shingle size must be at least 1')
    if not tokens:
        return ()
    if len(tokens) <= size:
        payload = ' '.join(tokens)
        return (hashlib.sha1(payload.encode('utf-8')).hexdigest(),)
    return tuple(
        hashlib.sha1(' '.join(tokens[index:index + size]).encode('utf-8')).hexdigest()
        for index in range(len(tokens) - size + 1)
    )


def jaccard(left: Iterable[str], right: Iterable[str]) -> float:
    first = set(left)
    second = set(right)
    if not first and not second:
        return 1.0
    if not first or not second:
        return 0.0
    return len(first & second) / len(first | second)


def split_paragraphs(text: str) -> list[str]:
    return [part.strip() for part in _PARAGRAPH_RE.split(text) if part.strip()]


@dataclass(frozen=True)
class Match:
    source: str
    paragraph: int
    duplicate_of_source: str
    duplicate_of_paragraph: int
    score: float


class SQLiteIndex:
    def __init__(self, path: str = ':memory:') -> None:
        self.connection = sqlite3.connect(path)
        self.connection.execute(
            'CREATE TABLE IF NOT EXISTS paragraphs ('
            'id INTEGER PRIMARY KEY AUTOINCREMENT, '
            'source TEXT NOT NULL, '
            'paragraph INTEGER NOT NULL, '
            'text TEXT NOT NULL, '
            'shingles TEXT NOT NULL)'
        )
        self.connection.commit()

    def find_match(self, shingles: Sequence[str], threshold: float) -> tuple[str, int, float] | None:
        best: tuple[str, int, float] | None = None
        best_score = 0.0
        rows = self.connection.execute('SELECT source, paragraph, shingles FROM paragraphs')
        for source, paragraph, stored in rows:
            score = jaccard(shingles, json.loads(stored))
            if score > best_score:
                best_score = score
                best = (source, paragraph, score)
        if best is not None and best_score >= threshold:
            return best
        return None

    def add(self, source: str, paragraph: int, text: str, shingles: Sequence[str]) -> None:
        self.connection.execute(
            'INSERT INTO paragraphs (source, paragraph, text, shingles) VALUES (?, ?, ?, ?)',
            (source, paragraph, text, json.dumps(list(shingles))),
        )
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()


def iter_text_files(root: Path) -> Iterable[Path]:
    if root.is_file():
        yield root
        return
    yield from sorted(root.rglob('*.txt'))


def process_corpus(
    root: Path,
    shingle_size: int,
    threshold: float,
    db_path: str = ':memory:',
) -> tuple[list[Match], int, int]:
    if not root.exists():
        raise FileNotFoundError(root)
    index = SQLiteIndex(db_path)
    matches: list[Match] = []
    file_count = 0
    paragraph_count = 0
    try:
        for path in iter_text_files(root):
            file_count += 1
            text = path.read_text(encoding='utf-8')
            for number, paragraph in enumerate(split_paragraphs(text), start=1):
                tokens = tokenize(paragraph)
                if not tokens:
                    continue
                paragraph_count += 1
                hashes = shingle_hashes(tokens, shingle_size)
                match = index.find_match(hashes, threshold)
                if match is None:
                    index.add(str(path), number, paragraph, hashes)
                    continue
                matches.append(Match(str(path), number, match[0], match[1], match[2]))
    finally:
        index.close()
    return matches, file_count, paragraph_count
