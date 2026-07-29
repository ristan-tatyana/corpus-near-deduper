# corpus-near-deduper

Finds near-duplicate paragraphs in a text corpus by comparing hashed word shingles with Jaccard similarity. Results report the first matching paragraph and a score.

```
python -m corpusdedupe.cli corpus/ --shingle 5 --threshold 0.9
```

Paragraphs are split on blank lines. Only `.txt` files are read, and the scan is deterministic by path order.
The threshold is the minimum Jaccard score for a match.
