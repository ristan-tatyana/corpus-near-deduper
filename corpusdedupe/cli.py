'''Command line interface for corpusdedupe.'''

import argparse
import json
import sys
from pathlib import Path

from .dedupe import process_corpus


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='corpusdedupe',
        description='Find near-duplicate paragraphs in a text corpus.',
    )
    parser.add_argument('corpus', type=Path, help='file or directory to scan')
    parser.add_argument('--shingle', type=int, default=5, help='words per shingle')
    parser.add_argument('--threshold', type=float, default=0.9, help='minimum Jaccard score')
    parser.add_argument('--db', default=':memory:', help='SQLite database path')
    parser.add_argument('--json', action='store_true', help='emit JSON output')
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.shingle < 1:
        parser.error('--shingle must be at least 1')
    if not 0.0 <= args.threshold <= 1.0:
        parser.error('--threshold must be between 0 and 1')
    try:
        matches, files, paragraphs = process_corpus(
            args.corpus,
            args.shingle,
            args.threshold,
            args.db,
        )
    except FileNotFoundError:
        print(f'corpus not found: {args.corpus}', file=sys.stderr)
        return 2
    if args.json:
        payload = {
            'files': files,
            'paragraphs': paragraphs,
            'duplicates': [match.__dict__ for match in matches],
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        for match in matches:
            print(
                f'{match.source}:{match.paragraph} -> '
                f'{match.duplicate_of_source}:{match.duplicate_of_paragraph} '
                f'({match.score:.3f})'
            )
        print(f'scanned {files} files, {paragraphs} paragraphs, {len(matches)} duplicates')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
