from pathlib import Path

from reposcribe.scanner import ScanOptions, scan


def _write(root: Path, rel: str, content: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def test_scan_respects_gitignore(tmp_path: Path):
    _write(tmp_path, "app.py", "print('hi')")
    _write(tmp_path, "build/output.py", "generated")
    _write(tmp_path, ".gitignore", "build/\n")

    files = scan(ScanOptions(root=tmp_path))
    rel_paths = {f.rel_path for f in files}

    assert "app.py" in rel_paths
    assert "build/output.py" not in rel_paths


def test_scan_skips_binary_extensions(tmp_path: Path):
    _write(tmp_path, "app.py", "print('hi')")
    (tmp_path / "image.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00")

    files = scan(ScanOptions(root=tmp_path))
    rel_paths = {f.rel_path for f in files}

    assert "app.py" in rel_paths
    assert "image.png" not in rel_paths


def test_scan_include_glob_filters(tmp_path: Path):
    _write(tmp_path, "app.py", "print('hi')")
    _write(tmp_path, "README.md", "# hi")

    files = scan(ScanOptions(root=tmp_path, include_globs=["*.py"]))
    rel_paths = {f.rel_path for f in files}

    assert rel_paths == {"app.py"}


def test_scan_truncates_large_files(tmp_path: Path):
    _write(tmp_path, "big.py", "x = 1\n" * 100_000)

    files = scan(ScanOptions(root=tmp_path, max_file_bytes=100))
    assert len(files) == 1
    assert files[0].truncated is True
    assert len(files[0].content.encode("utf-8")) <= 100
