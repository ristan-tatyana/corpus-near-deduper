import tempfile
import unittest
from pathlib import Path

from corpusdedupe.dedupe import (
    jaccard,
    process_corpus,
    shingle_hashes,
    split_paragraphs,
    tokenize,
)


class TokenizeTest(unittest.TestCase):
    def test_normalizes_case_and_punctuation(self):
        self.assertEqual(tokenize('The QUICK fox, it jumps.'), ['the', 'quick', 'fox', 'it', 'jumps'])


class ShingleTest(unittest.TestCase):
    def test_short_text_produces_one_hash(self):
        hashes = shingle_hashes(['alpha', 'beta'], 5)
        self.assertEqual(len(hashes), 1)

    def test_rejects_zero_size(self):
        with self.assertRaises(ValueError):
            shingle_hashes(['alpha'], 0)


class JaccardTest(unittest.TestCase):
    def test_identical_sets_score_one(self):
        self.assertEqual(jaccard(['a', 'b'], ['a', 'b']), 1.0)

    def test_disjoint_sets_score_zero(self):
        self.assertEqual(jaccard(['a'], ['b']), 0.0)


class ParagraphTest(unittest.TestCase):
    def test_splits_on_blank_lines(self):
        self.assertEqual(split_paragraphs('one\n\n two \n\n'), ['one', 'two'])


class ProcessCorpusTest(unittest.TestCase):
    def test_flags_near_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.txt').write_text(
                'The quick brown fox jumps over the lazy dog.\n\n'
                'The weather is mild today.',
                encoding='utf-8',
            )
            (root / 'b.txt').write_text(
                'The quick brown fox jumps over the lazy dog.\n\n'
                'A different paragraph about databases.',
                encoding='utf-8',
            )
            matches, files, paragraphs = process_corpus(root, shingle_size=3, threshold=0.8)
            self.assertEqual(files, 2)
            self.assertEqual(paragraphs, 4)
            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0].duplicate_of_source, str(root / 'a.txt'))
            self.assertEqual(matches[0].score, 1.0)


if __name__ == '__main__':
    unittest.main()
