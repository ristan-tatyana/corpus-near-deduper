# corpus-near-deduper

Finds near-duplicate paragraphs in a text corpus by comparing hashed word shingles with Jaccard similarity.

```
python -m corpusdedupe.cli corpus/ --shingle 5 --threshold 0.9
```
