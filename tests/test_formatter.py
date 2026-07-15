from reposcribe.formatter import pack_markdown, pack_xml, render_tree
from reposcribe.scanner import ScannedFile
from pathlib import Path


def test_render_tree_nests_directories():
    tree = render_tree(["a.py", "src/b.py", "src/pkg/c.py"])
    assert "a.py" in tree
    assert "src/" in tree
    assert "pkg/" in tree
    assert "c.py" in tree


def _fake_file(rel_path: str, content: str) -> ScannedFile:
    return ScannedFile(abs_path=Path(rel_path), rel_path=rel_path, size_bytes=len(content), content=content)


def test_pack_markdown_includes_file_content_and_language_hint():
    files = [_fake_file("main.py", "print('hi')")]
    out = pack_markdown(files, tree="main.py")
    assert "```python" in out
    assert "print('hi')" in out
    assert "main.py" in out


def test_pack_xml_wraps_files_with_path_attribute():
    files = [_fake_file("main.py", "print('hi')")]
    out = pack_xml(files, tree="main.py")
    assert '<file path="main.py">' in out
    assert "print('hi')" in out
    assert "</file>" in out
