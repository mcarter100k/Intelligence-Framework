"""skill_freshness.py — is each installed skill exactly what its source builds?
(docs/specs/skill_freshness_spec.md; owner ruling U1, 2026-11-30)

Builds foundation/ with the real foundation/build_skill.sh into a temp
directory, then compares every file's sha256 against ~/.claude/skills/<skill>,
in both directions. Read-only on the installed skills; the temp build is
removed. A difference is reported, never repaired: whether the source or the
installed copy is right is the owner's call.

  python3 scripts/skill_freshness.py      (from the project folder)
      prints the lines; exit 1 on SKILL DRIFT or SKILL CHECK UNAVAILABLE.
The weekly heartbeat calls report().
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

IGNORED = {"__pycache__", ".DS_Store"}
MAX_LISTED = 5


def tree(root):
    """{relative path: sha256} for every file under root, ignoring caches."""
    out = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in IGNORED)
        for f in files:
            if f in IGNORED:
                continue
            p = os.path.join(d, f)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, root)] = hashlib.sha256(fh.read()).hexdigest()
    return out


def compare(built, installed):
    """(changed, only installed, only in source), each sorted."""
    a, b = tree(built), tree(installed)
    changed = sorted(k for k in a.keys() & b.keys() if a[k] != b[k])
    return changed, sorted(b.keys() - a.keys()), sorted(a.keys() - b.keys())


def _listed(kind, names):
    shown = ", ".join(names[:MAX_LISTED])
    more = f" (+{len(names) - MAX_LISTED} more)" if len(names) > MAX_LISTED else ""
    return f"{kind} {shown}{more}"


def check(proj, skills_dir, builder=None):
    """Heartbeat lines comparing skills_dir with a fresh build of proj's source."""
    builder = builder or os.path.join(proj, "foundation", "build_skill.sh")
    if not os.path.isfile(builder):
        return [f"skills: SKILL CHECK UNAVAILABLE (no builder at {builder})"]
    tmp = tempfile.mkdtemp(prefix="skill_freshness_")
    try:
        r = subprocess.run(["/bin/bash", builder, tmp], capture_output=True,
                           text=True, timeout=120)
        if r.returncode != 0:
            why = (r.stderr.strip().splitlines() or ["no output"])[-1]
            return [f"skills: SKILL CHECK UNAVAILABLE (build failed: {why})"]
        built = sorted(n for n in os.listdir(tmp) if os.path.isdir(os.path.join(tmp, n)))
        if not built:
            return ["skills: SKILL CHECK UNAVAILABLE (the build produced no skill)"]
        lines = []
        for name in built:
            inst = os.path.join(skills_dir, name)
            if not os.path.isdir(inst):
                lines.append(f"skills: SKILL DRIFT {name}: not installed")
                continue
            changed, extra, missing = compare(os.path.join(tmp, name), inst)
            if changed or extra or missing:
                parts = [_listed(k, v) for k, v in (("changed", changed),
                                                     ("only installed", extra),
                                                     ("only in source", missing)) if v]
                lines.append(f"skills: SKILL DRIFT {name}: " + "; ".join(parts))
            else:
                n = len(tree(inst))
                lines.append(f"skills: {name} in step with source ({n} files)")
        others = sorted(n for n in (os.listdir(skills_dir) if os.path.isdir(skills_dir) else [])
                        if n not in built and not n.startswith("_")
                        and os.path.isdir(os.path.join(skills_dir, n)))
        if others:
            lines.append("skills: no source in this repo, not checked: " + ", ".join(others))
        return lines
    except Exception as e:                      # loud, never a silent pass
        return [f"skills: SKILL CHECK UNAVAILABLE ({type(e).__name__}: {e})"]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def report(proj=None, skills_dir=None):
    return check(proj or os.getcwd(),
                 skills_dir or os.path.join(os.path.expanduser("~"), ".claude", "skills"))


def main():
    lines = report()
    print("\n".join(lines))
    bad = any("SKILL DRIFT" in ln or "SKILL CHECK UNAVAILABLE" in ln for ln in lines)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
