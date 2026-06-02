"""Tests for scout - code annotation scanner."""

import sys
import os
import json
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scout import scan_file, walk_files, format_text, format_json, DEFAULT_TAGS


def _make_file(content, suffix=".py"):
    """Create a temp file with content, return Path."""
    tmp = tempfile.NamedTemporaryFile(suffix=suffix, mode="w", delete=False, encoding="utf-8")
    tmp.write(content)
    tmp.close()
    p = Path(tmp.name)
    return p


def test_detect_todo():
    p = _make_file("# TODO: implement this\n")
    try:
        results = scan_file(p)
        assert len(results) == 1
        assert results[0]["tag"] == "TODO"
        assert results[0]["line"] == 1
    finally:
        p.unlink()


def test_detect_fixme():
    p = _make_file("// FIXME: this is broken\n")
    try:
        results = scan_file(p)
        assert len(results) == 1
        assert results[0]["tag"] == "FIXME"
    finally:
        p.unlink()


def test_detect_hack():
    p = _make_file("/* HACK: workaround */\n")
    try:
        results = scan_file(p)
        assert len(results) == 1
        assert results[0]["tag"] == "HACK"
    finally:
        p.unlink()


def test_detect_xxx():
    p = _make_file("<!-- XXX: dangerous -->\n")
    try:
        results = scan_file(p)
        assert len(results) == 1
        assert results[0]["tag"] == "XXX"
    finally:
        p.unlink()


def test_detect_note():
    p = _make_file("# NOTE: this is important\n")
    try:
        results = scan_file(p)
        assert len(results) == 1
        assert results[0]["tag"] == "NOTE"
    finally:
        p.unlink()


def test_detect_bug():
    p = _make_file("-- BUG: off by one\n")
    try:
        results = scan_file(p)
        assert len(results) == 1
        assert results[0]["tag"] == "BUG"
    finally:
        p.unlink()


def test_detect_optimize():
    p = _make_file("# OPTIMIZE: slow loop\n")
    try:
        results = scan_file(p)
        assert len(results) == 1
        assert results[0]["tag"] == "OPTIMIZE"
    finally:
        p.unlink()


def test_multiple_tags_same_file():
    content = "# TODO: first\n# FIXME: second\n# HACK: third\n"
    p = _make_file(content)
    try:
        results = scan_file(p)
        assert len(results) == 3
        assert results[0]["tag"] == "TODO"
        assert results[1]["tag"] == "FIXME"
        assert results[2]["tag"] == "HACK"
    finally:
        p.unlink()


def test_tag_filter():
    p = _make_file("# TODO: one\n# NOTE: two\n")
    try:
        results = scan_file(p, tags=["TODO"])
        assert len(results) == 1
        assert results[0]["tag"] == "TODO"
    finally:
        p.unlink()


def test_empty_file():
    p = _make_file("")
    try:
        results = scan_file(p)
        assert len(results) == 0
    finally:
        p.unlink()


def test_no_annotation():
    p = _make_file("print('hello world')\n")
    try:
        results = scan_file(p)
        assert len(results) == 0
    finally:
        p.unlink()


def test_case_insensitive():
    p = _make_file("# todo: lowercase\n# Fixme: mixed\n")
    try:
        results = scan_file(p)
        assert len(results) == 2
        assert results[0]["tag"] == "TODO"
        assert results[1]["tag"] == "FIXME"
    finally:
        p.unlink()


def test_tag_in_string_not_comment():
    """Tag in a regular string should still be detected (tool is content-agnostic)."""
    p = _make_file('message = "TODO: remember milk"\n')
    try:
        results = scan_file(p)
        assert len(results) == 1
    finally:
        p.unlink()


def test_colon_variants():
    """Tags can be followed by various separators."""
    p = _make_file("# TODO: colon\n# TODO - dash\n# TODO: space\n")
    try:
        results = scan_file(p)
        # All three should match
        assert len(results) == 3, f"Expected 3, got {len(results)}: {results}"
    finally:
        p.unlink()


def test_text_output_empty():
    out = format_text([])
    assert "no annotations" in out


def test_text_output_with_results():
    results = [
        {"file": "/a.py", "line": 5, "tag": "TODO", "text": "do something"},
        {"file": "/b.py", "line": 10, "tag": "FIXME", "text": ""},
    ]
    out = format_text(results)
    assert "/a.py" in out
    assert "/b.py" in out
    assert "TODO" in out
    assert "FIXME" in out
    assert "Total: 2" in out


def test_text_output_with_context():
    results = [
        {"file": "/a.py", "line": 5, "tag": "TODO", "text": "do something"},
    ]
    out = format_text(results, show_context=True)
    assert "do something" in out


def test_json_output():
    results = [
        {"file": "/a.py", "line": 5, "tag": "TODO", "text": "do it"},
    ]
    out = format_json(results)
    data = json.loads(out)
    assert data["count"] == 1
    assert data["annotations"][0]["tag"] == "TODO"


def test_walk_files_single_file():
    p = _make_file("# TODO: test\n", suffix=".py")
    try:
        files = list(walk_files([str(p)]))
        assert len(files) == 1
        assert files[0] == p.resolve()
    finally:
        p.unlink()


def test_walk_files_skip_binary_ext():
    p = _make_file("binary-ish", suffix=".pyc")
    try:
        files = list(walk_files([str(p)]))
        assert len(files) == 0
    finally:
        p.unlink()


def test_walk_files_missing_path():
    """Should warn but not crash on missing paths."""
    files = list(walk_files(["/nonexistent/path/42"]))
    assert len(files) == 0


def test_binary_extensions_skipped():
    from scout import BINARY_EXTENSIONS
    assert ".pyc" in BINARY_EXTENSIONS
    assert ".png" in BINARY_EXTENSIONS
    assert ".exe" in BINARY_EXTENSIONS


def test_skip_dirs_configured():
    from scout import SKIP_DIRS
    assert ".git" in SKIP_DIRS
    assert "__pycache__" in SKIP_DIRS
    assert "node_modules" in SKIP_DIRS
