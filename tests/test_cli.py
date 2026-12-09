import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from corpusdedupe.cli import main


class CliJsonTest(unittest.TestCase):
    def test_json_output_reports_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.txt').write_text(
                'Alpha beta gamma delta epsilon.\n\nSecond paragraph.',
                encoding='utf-8',
            )
            (root / 'b.txt').write_text(
                'Alpha beta gamma delta epsilon.\n\nThird paragraph.',
                encoding='utf-8',
            )
            output = StringIO()
            with redirect_stdout(output):
                code = main([str(root), '--shingle', '3', '--threshold', '0.8', '--json'])
            self.assertEqual(code, 0)
            payload = json.loads(output.getvalue())
            self.assertEqual(payload['files'], 2)
            self.assertEqual(len(payload['duplicates']), 1)
