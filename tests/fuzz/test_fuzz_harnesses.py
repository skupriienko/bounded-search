"""Dual-mode fuzz harness (atheris + pytest deterministic adversarial corpus)."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import pytest

from bounded_search import BoundedSearchFunnel, truncate_line

try:
    import atheris  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    atheris = None


def fuzz_one_input(data: bytes, work_dir: Path | None = None) -> None:
    """Fuzz target for truncate_line and BoundedSearchFunnel."""
    if atheris is not None:
        fdp = atheris.FuzzedDataProvider(data)
        line = fdp.ConsumeUnicodeNoSurrogates(512)
        query = fdp.ConsumeUnicodeNoSurrogates(24) or "q"
    else:
        text = data.decode("utf-8", errors="ignore")
        line = text
        query = (text[:12].strip() or "q").replace("\x00", "q")

    out = truncate_line(line, max_bytes=250)
    assert isinstance(out, str)

    if work_dir is not None:
        p = work_dir / "fuzz.txt"
        p.write_text(line, encoding="utf-8")
        res = BoundedSearchFunnel(str(work_dir)).execute_funnel(query, max_matches_threshold=50)
        assert res["status"] in {"NOT_FOUND", "OVERFLOW_WARNING", "SUCCESS"}
    else:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "fuzz.txt"
            p.write_text(line, encoding="utf-8")
            res = BoundedSearchFunnel(tmp).execute_funnel(query, max_matches_threshold=50)
            assert res["status"] in {"NOT_FOUND", "OVERFLOW_WARNING", "SUCCESS"}


def _build_adversarial_corpus() -> list[bytes]:
    seeds: list[bytes] = [
        b"",
        b"A" * 1000,
        b"\xf0\x9f\x9a\x80" * 100,
        b"line1\nline2\r\nline3",
        b'quote"and\\backslash\n',
    ]
    for i in range(300):
        seeds.append(bytes([(i * 41 + j * 17) % 256 for j in range((i % 64) + 1)]))
    return seeds


def test_fuzz_corpus_regression(tmp_path: Path) -> None:
    corpus = _build_adversarial_corpus()
    assert len(corpus) >= 300
    for sample in corpus:
        fuzz_one_input(sample, work_dir=tmp_path)


@pytest.mark.fuzz_long
def test_atheris_smoke_skip_unless_available() -> None:
    if atheris is None:
        pytest.skip("atheris not installed in current environment")
    atheris.Setup(sys.argv[:1], fuzz_one_input)
