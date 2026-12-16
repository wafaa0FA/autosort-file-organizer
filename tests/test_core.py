import hashlib
import os
import time
from pathlib import Path

import pytest

from autosort import core
from autosort.cli import main


def mk(root: Path, names, content="x"):
    for n in names:
        p = root / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content + n)


def snapshot(root: Path):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file() and ".autosort" not in p.parts}


def test_category_mapping():
    assert core.category_for(Path("a.JPG")) == "Images"
    assert core.category_for(Path("a.unknown")) == "Other"
    assert core.category_for(Path("noext")) == "Other"


def test_plan_does_not_modify(tmp_path):
    mk(tmp_path, ["a.jpg", "b.pdf"])
    before = snapshot(tmp_path)
    moves = core.plan(tmp_path)
    assert len(moves) == 2
    assert snapshot(tmp_path) == before


def test_apply_and_undo_roundtrip(tmp_path):
    mk(tmp_path, ["a.jpg", "b.pdf", "c.zip", "d.weird"])
    before = snapshot(tmp_path)
    res = core.apply(tmp_path, core.plan(tmp_path))
    assert res["moved"] == 4 and not res["errors"]
    assert (tmp_path / "Images" / "a.jpg").exists()
    core.undo(tmp_path)
    assert snapshot(tmp_path) == before
    assert not (tmp_path / "Images").exists()  # created dirs cleaned


def test_collision_gets_suffix(tmp_path):
    mk(tmp_path, ["a.jpg"])
    mk(tmp_path, ["Images/a.jpg"], content="other")
    moves = core.plan(tmp_path)
    assert moves[0].dst.endswith("a (1).jpg")


def test_modes(tmp_path):
    mk(tmp_path, ["a.jpg"])
    t = time.mktime((2024, 3, 5, 0, 0, 0, 0, 0, -1))
    os.utime(tmp_path / "a.jpg", (t, t))
    assert Path(core.plan(tmp_path, "date")[0].dst).parent.as_posix().endswith("2024/03")
    assert Path(core.plan(tmp_path, "extension")[0].dst).parent.name == "jpg"
    assert Path(core.plan(tmp_path, "category-date")[0].dst).parent.as_posix().endswith("Images/2024/03")


def test_recursive_and_hidden(tmp_path):
    mk(tmp_path, ["sub/a.jpg", ".hidden.jpg", "b.txt"])
    assert len(core.plan(tmp_path, recursive=False)) == 1
    assert len(core.plan(tmp_path, recursive=True)) == 2


def test_undo_skips_modified_state(tmp_path):
    mk(tmp_path, ["a.jpg", "b.jpg"])
    core.apply(tmp_path, core.plan(tmp_path))
    (tmp_path / "Images" / "a.jpg").unlink()  # user deleted one
    r = core.undo(tmp_path)
    assert r["restored"] == 1 and r["skipped"][0]["reason"] == "missing"


def test_undo_when_original_path_taken(tmp_path):
    mk(tmp_path, ["a.jpg"])
    core.apply(tmp_path, core.plan(tmp_path))
    mk(tmp_path, ["a.jpg"], content="new")
    r = core.undo(tmp_path)
    assert r["restored"] == 0 and r["skipped"][0]["reason"] == "original path occupied"


def test_errors(tmp_path):
    with pytest.raises(core.AutoSortError):
        core.undo(tmp_path)
    with pytest.raises(core.AutoSortError):
        core.plan(tmp_path / "nope")
    with pytest.raises(core.AutoSortError):
        core.plan(tmp_path, "bogus")


def test_cli_end_to_end(tmp_path, capsys):
    mk(tmp_path, ["a.jpg", "b.pdf"])
    assert main(["sort", str(tmp_path), "--dry-run"]) == 0
    assert (tmp_path / "a.jpg").exists()
    assert main(["sort", str(tmp_path)]) == 0
    assert (tmp_path / "Images" / "a.jpg").exists()
    assert main(["history", str(tmp_path)]) == 0
    assert main(["undo", str(tmp_path)]) == 0
    assert (tmp_path / "a.jpg").exists()
    assert main(["undo", str(tmp_path)]) == 2  # nothing left


def test_cli_demo(capsys):
    assert main(["demo"]) == 0
    assert "Restored" in capsys.readouterr().out
