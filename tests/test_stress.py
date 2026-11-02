#!/usr/bin/env python3
"""test_stress.py — Comprehensive Stress & Sentinel Test Suite for SearchKit."""

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from bounded_search.searchkit import (
    check_exists,
    count_matches,
    locate_files,
    read_matches,
    read_window,
    truncate_line,
    MAX_RESULTS,
    MAX_LINE_WIDTH,
)
from bounded_search.funnel import BoundedSearchFunnel


class TestSearchKitStress(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        # Generate 100 files with varied patterns and a huge minified line
        for i in range(100):
            p = self.root / f"file_{i:03d}.py"
            lines = [f"# Line {j} in file {i}" for j in range(20)]
            if i % 2 == 0:
                lines.append(f"TARGET_SYMBOL = 'FOUND_{i}'")
            if i == 0:
                # Add a 20,000-byte minified line
                lines.append("MINIFIED_BLOB=" + ("x" * 20000))
            p.write_text("\n".join(lines), encoding="utf-8")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_01_exists_zero_token_exit_codes(self):
        """Step 1: Check existence returns 0 if present, 1 if absent."""
        self.assertEqual(check_exists("TARGET_SYMBOL", str(self.root)), 0)
        self.assertEqual(check_exists("NON_EXISTENT_MAGIC_XYZ", str(self.root)), 1)

    def test_02_count_matches_aggregation(self):
        """Step 2: Count matches across files."""
        total = count_matches("TARGET_SYMBOL", str(self.root))
        self.assertEqual(total, 50)

    def test_03_locate_files_sentinel_overflow(self):
        """Step 3: Locate returns exactly up to MAX_RESULTS (50) and reports overflow."""
        # Query that matches in all 100 files
        files, overflow = locate_files("Line 1", str(self.root))
        self.assertEqual(len(files), MAX_RESULTS)
        self.assertEqual(overflow, 50)

    def test_04_line_width_truncation_protection(self):
        """Line width protection: 20,000-byte minified line truncated to 250 bytes."""
        minified_line = "A" * 20000
        truncated = truncate_line(minified_line)
        self.assertLessEqual(len(truncated.encode("utf-8")), MAX_LINE_WIDTH + 60)
        self.assertIn("[truncated 19750 bytes]", truncated)

    def test_05_window_bounded_slice_reading(self):
        """Step 4: Window reading strictly limits to requested/max lines."""
        target_file = self.root / "file_000.py"
        lines = read_window(str(target_file), start=5, lines=10)
        self.assertEqual(len(lines), 10)
        self.assertTrue(lines[0].startswith("5: "))

    def test_06_automated_funnel_stress(self):
        """Stress: Execute 50 automated 4-step funnels (20,000 file inspections); test latency."""
        funnel = BoundedSearchFunnel(str(self.root))
        t0 = time.time()
        for i in range(50):
            res = funnel.execute_funnel("TARGET_SYMBOL", glob="*.py")
            self.assertEqual(res["status"], "SUCCESS")
            self.assertEqual(res["total_matches"], 50)
        elapsed = time.time() - t0
        print(f"\n[STRESS] 50 funnels (20,000 file scans) executed in {elapsed:.3f}s ({50/elapsed:.1f} funnels/sec)")
        self.assertLess(elapsed, 3.0, "50 funnels should complete in under 3.0 seconds")


if __name__ == "__main__":
    unittest.main()
