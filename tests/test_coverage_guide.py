"""Reconcile published guide figures with the current coverage exports."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from coverage_guide import GUIDE, refresh


class CoverageGuide(unittest.TestCase):
    def test_published_coverage(self):
        text = GUIDE.read_text()
        self.assertEqual(refresh(text), text, 'Run python scripts/coverage_guide.py')
