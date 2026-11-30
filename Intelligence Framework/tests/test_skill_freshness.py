"""
test_skill_freshness.py
───────────────────────
Pins scripts/skill_freshness.py (docs/specs/skill_freshness_spec.md, owner
ruling U1): installed skills are hashed against a fresh build of their source,
both directions, caches ignored; skills with no source are listed, never
passed; a failing build is UNAVAILABLE, never "in step". The wrapper-level
tests (the heartbeat's notification) are in test_wrapper_behavior.py.
"""
import os
import shutil
import subprocess
import sys

import pytest

from _paths import ROOT
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import skill_freshness as sf  # noqa: E402

BUILDER = os.path.join(ROOT, "foundation", "build_skill.sh")


def _write(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text)


def _fake_builder(tmp_path, body):
    """A builder that makes skill 'alpha' (SKILL.md + scripts/a.py) in $1."""
    b = tmp_path / "build.sh"
    b.write_text("#!/bin/bash\n" + body)
    return str(b)


GOOD = ('mkdir -p "$1/alpha/scripts"; printf "skill\\n" > "$1/alpha/SKILL.md"; '
        'printf "x=1\\n" > "$1/alpha/scripts/a.py"\n')


def _installed(tmp_path):
    inst = tmp_path / "skills"
    _write(inst, "alpha/SKILL.md", "skill\n")
    _write(inst, "alpha/scripts/a.py", "x=1\n")
    return inst


def test_identical_is_in_step(tmp_path):
    lines = sf.check(str(tmp_path), str(_installed(tmp_path)), _fake_builder(tmp_path, GOOD))
    assert lines == ["skills: alpha in step with source (2 files)"]


def test_changed_byte_is_drift_naming_the_file(tmp_path):
    inst = _installed(tmp_path)
    _write(inst, "alpha/SKILL.md", "skill edited by hand\n")
    lines = sf.check(str(tmp_path), str(inst), _fake_builder(tmp_path, GOOD))
    assert lines == ["skills: SKILL DRIFT alpha: changed SKILL.md"]


def test_extra_and_missing_files_are_drift_both_directions(tmp_path):
    inst = _installed(tmp_path)
    os.remove(inst / "alpha" / "scripts" / "a.py")
    _write(inst, "alpha/references/new.md", "added\n")
    lines = sf.check(str(tmp_path), str(inst), _fake_builder(tmp_path, GOOD))
    assert lines == ["skills: SKILL DRIFT alpha: only installed references/new.md; "
                     "only in source scripts/a.py"]


def test_a_skill_that_is_not_installed_is_drift(tmp_path):
    lines = sf.check(str(tmp_path), str(tmp_path / "empty"), _fake_builder(tmp_path, GOOD))
    assert lines == ["skills: SKILL DRIFT alpha: not installed"]


def test_caches_are_ignored(tmp_path):
    inst = _installed(tmp_path)
    _write(inst, "alpha/scripts/__pycache__/a.cpython-314.pyc", "bytecode")
    _write(inst, "alpha/.DS_Store", "finder")
    lines = sf.check(str(tmp_path), str(inst), _fake_builder(tmp_path, GOOD))
    assert lines == ["skills: alpha in step with source (2 files)"]


def test_unbuilt_skills_are_listed_not_passed_and_archive_skipped(tmp_path):
    inst = _installed(tmp_path)
    _write(inst, "pick-analysis/SKILL.md", "other\n")
    _write(inst, "no-guess/SKILL.md", "other\n")
    _write(inst, "_archive/2026-11-21/x/SKILL.md", "old\n")
    lines = sf.check(str(tmp_path), str(inst), _fake_builder(tmp_path, GOOD))
    assert lines[-1] == "skills: no source in this repo, not checked: no-guess, pick-analysis"


def test_failing_build_is_unavailable(tmp_path):
    lines = sf.check(str(tmp_path), str(_installed(tmp_path)),
                     _fake_builder(tmp_path, 'echo "boom" >&2; exit 3\n'))
    assert lines == ["skills: SKILL CHECK UNAVAILABLE (build failed: boom)"]


def test_a_build_with_no_skill_is_unavailable(tmp_path):
    lines = sf.check(str(tmp_path), str(_installed(tmp_path)), _fake_builder(tmp_path, "exit 0\n"))
    assert lines == ["skills: SKILL CHECK UNAVAILABLE (the build produced no skill)"]


def test_no_builder_is_unavailable(tmp_path):
    lines = sf.check(str(tmp_path), str(_installed(tmp_path)))
    assert len(lines) == 1 and lines[0].startswith("skills: SKILL CHECK UNAVAILABLE (no builder at")


def test_long_lists_are_capped(tmp_path):
    inst = _installed(tmp_path)
    for i in range(7):
        _write(inst, f"alpha/extra/{i}.md", "x")
    lines = sf.check(str(tmp_path), str(inst), _fake_builder(tmp_path, GOOD))
    assert lines[0].endswith("extra/4.md (+2 more)"), lines


def test_temp_build_is_removed(tmp_path, monkeypatch):
    made = []
    real = sf.tempfile.mkdtemp
    monkeypatch.setattr(sf.tempfile, "mkdtemp", lambda **k: made.append(real(**k)) or made[-1])
    sf.check(str(tmp_path), str(_installed(tmp_path)), _fake_builder(tmp_path, GOOD))
    assert made and not os.path.exists(made[0])


def test_real_build_against_itself_is_in_step(tmp_path):
    """Positive control for the real build path: install with the real builder,
    then check against a second real build."""
    inst = tmp_path / "skills"
    r = subprocess.run(["/bin/bash", BUILDER, str(inst)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    lines = sf.check(ROOT, str(inst))
    assert [ln.split(" in step")[0] for ln in lines] == [
        "skills: evidence-validation", "skills: trading-foundation"], lines


def test_real_build_with_one_edit_is_drift(tmp_path):
    inst = tmp_path / "skills"
    subprocess.run(["/bin/bash", BUILDER, str(inst)], check=True, capture_output=True)
    with open(inst / "trading-foundation" / "references" / "methodology.md", "a") as f:
        f.write("\nedited in place\n")
    lines = sf.check(ROOT, str(inst))
    assert "skills: SKILL DRIFT trading-foundation: changed references/methodology.md" in lines
    assert any(ln.startswith("skills: evidence-validation in step") for ln in lines)


def test_cli_exit_codes(tmp_path):
    inst = tmp_path / "home" / ".claude" / "skills"
    subprocess.run(["/bin/bash", BUILDER, str(inst)], check=True, capture_output=True)
    env = dict(os.environ, HOME=str(tmp_path / "home"))
    run = lambda: subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "skill_freshness.py")],
                                 cwd=ROOT, env=env, capture_output=True, text=True)
    r = run()
    assert r.returncode == 0 and "in step" in r.stdout, r.stdout + r.stderr
    shutil.rmtree(inst / "evidence-validation")
    r = run()
    assert r.returncode == 1 and "SKILL DRIFT evidence-validation: not installed" in r.stdout
