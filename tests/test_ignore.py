from reposcribe.ignore import IgnoreSpec


def test_simple_extension_pattern():
    spec = IgnoreSpec.from_lines(["*.pyc"])
    assert spec.is_ignored("foo.pyc", is_dir=False)
    assert not spec.is_ignored("foo.py", is_dir=False)


def test_directory_only_pattern():
    spec = IgnoreSpec.from_lines(["node_modules/"])
    assert spec.is_ignored("node_modules", is_dir=True)
    assert not spec.is_ignored("node_modules", is_dir=False)


def test_anchored_pattern_only_matches_root():
    spec = IgnoreSpec.from_lines(["/build"])
    assert spec.is_ignored("build", is_dir=True)
    assert not spec.is_ignored("src/build", is_dir=True)


def test_unanchored_pattern_matches_any_depth():
    spec = IgnoreSpec.from_lines(["__pycache__/"])
    assert spec.is_ignored("__pycache__", is_dir=True)
    assert spec.is_ignored("src/pkg/__pycache__", is_dir=True)


def test_negation_reincludes_path():
    spec = IgnoreSpec.from_lines(["*.log", "!important.log"])
    assert spec.is_ignored("debug.log", is_dir=False)
    assert not spec.is_ignored("important.log", is_dir=False)


def test_comments_and_blank_lines_ignored():
    spec = IgnoreSpec.from_lines(["# comment", "", "*.tmp"])
    assert spec.is_ignored("scratch.tmp", is_dir=False)
