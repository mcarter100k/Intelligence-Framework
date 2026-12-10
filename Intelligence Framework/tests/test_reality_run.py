"""
test_reality_run.py — the Gate-2 tool must neutralize relative-path writes
and must CATCH any write that escapes into the project (AGENTS.md rule 10).

Runs scripts/reality_run.py against a throwaway project, never the real one.
"""
import importlib.util
from _paths import ROOT
import os
import sys
import textwrap

from _paths import ROOT as _ROOT
_spec = importlib.util.spec_from_file_location(
    "reality_run", os.path.join(_ROOT, "scripts", "reality_run.py"))
rr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rr)


def _project(tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "notification_log.csv").write_text("timestamp_utc\nA\n")
    (proj / ".env").write_text("export OANDA_API_KEY=abc\nOANDA_ACCOUNT_ID='42'\n")
    return proj


def _script(tmp_path, body):
    p = tmp_path / "target.py"
    p.write_text(textwrap.dedent(body))
    return str(p)


def test_relative_ledger_writes_land_in_the_copy_not_the_project(tmp_path, capsys):
    proj = _project(tmp_path)
    target = _script(tmp_path, """
        import os
        with open("notification_log.csv", "a") as f:
            f.write("B\\n")
        assert os.environ["OANDA_API_KEY"] == "abc"          # .env was loaded
        assert os.environ["OANDA_ACCOUNT_ID"] == "42"
    """)
    rc = rr.reality_run(str(proj), [target], python=sys.executable)
    out = capsys.readouterr().out
    assert rc == 0, out
    assert (proj / "notification_log.csv").read_text() == "timestamp_utc\nA\n"
    assert "ledger copy changed: notification_log.csv (2 -> 3 lines)" in out
    assert "UNCHANGED" in out


def test_a_write_that_escapes_into_the_project_fails_the_run(tmp_path, capsys):
    proj = _project(tmp_path)
    target = _script(tmp_path, f"""
        with open({str(proj / 'notification_log.csv')!r}, "a") as f:
            f.write("CONTAMINATED\\n")
    """)
    rc = rr.reality_run(str(proj), [target], python=sys.executable)
    out = capsys.readouterr().out
    assert rc == 2
    assert "##ALERT## REALITY RUN CHANGED THE PROJECT: notification_log.csv" in out


def test_no_env_runs_without_credentials(tmp_path, capsys):
    proj = _project(tmp_path)
    target = _script(tmp_path, """
        import os, sys
        sys.exit(0 if "OANDA_API_KEY" not in os.environ else 1)
    """)
    assert rr.reality_run(str(proj), [target], use_env=False,
                          python=sys.executable) == 0


def test_env_file_parsing_matches_shell_export_semantics(tmp_path):
    p = tmp_path / ".env"
    p.write_text("# comment\n\nA=1\nexport B=\"two\"\nC='3'\n")
    assert rr.load_env_file(str(p)) == {"A": "1", "B": "two", "C": "3"}


def test_a_briefing_failed_line_is_not_a_reality_run(tmp_path, capsys):
    """A target can exit 0 and still have failed. On 2026-09-29 the first
    version of this tool certified such a run (the GBP brief's error page)
    as a success."""
    proj = _project(tmp_path)
    target = _script(tmp_path, """
        print("BRIEFING FAILED: no D bars for gold (OANDA not configured)")
    """)
    rc = rr.reality_run(str(proj), [target], python=sys.executable)
    out = capsys.readouterr().out
    assert rc == 3
    assert "NOT a valid REALITY GATE" in out


# ── a failure is detected; a document discussing one is not (2026-10-17) ─────
# The decision-channel inventory quoted the outage's error text in its report
# and the old substring match exited 3 on a run that fetched and wrote fine.

def test_a_report_quoting_the_error_text_is_not_a_failure(tmp_path, capsys):
    proj = _project(tmp_path)
    target = _script(tmp_path, """
        print("| RUN ERRORED | 08-01 -> 09-09 | Framework error — do not trade: "
              "OANDA not configured — set OANDA_API_KEY ×117 | 118 run(s) |")
        print("The BRIEFING printed BRIEFING FAILED: no D bars on 2 mornings; and a")
        print("crash shows Traceback (most recent call last): at the top.")
    """)
    rc = rr.reality_run(str(proj), [target], python=sys.executable)
    assert rc == 0, capsys.readouterr().out


def test_a_caught_traceback_on_stderr_is_a_failure_even_with_exit_0(tmp_path, capsys):
    proj = _project(tmp_path)
    target = _script(tmp_path, """
        import traceback
        try:
            1 / 0
        except ZeroDivisionError:
            traceback.print_exc()
    """)
    assert rr.reality_run(str(proj), [target], python=sys.executable) == 3


def test_the_real_briefing_failure_is_a_failure(tmp_path, capsys, monkeypatch):
    """Printed by the real producer, not hand-typed: gold_briefing.main with
    a feed that returns nothing, on an open-market Wednesday."""
    import contextlib
    import io
    from datetime import datetime, timezone
    import gold_briefing
    import oanda_feed
    for fn in ("get_daily_bars", "get_h4_bars", "get_hourly_bars", "get_m15_bars"):
        monkeypatch.setattr(oanda_feed, fn, lambda *a, **k: None)
    monkeypatch.setattr(oanda_feed, "last_error", lambda: "OANDA not configured")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = gold_briefing.main([], now=datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc))
    assert rc == 2 and buf.getvalue().startswith("BRIEFING FAILED: "), buf.getvalue()
    src = tmp_path / "page.txt"
    src.write_text(buf.getvalue(), encoding="utf-8")
    proj = _project(tmp_path)
    target = _script(tmp_path, f"""
        import sys
        sys.stdout.write(open({str(src)!r}, encoding="utf-8").read())
    """)
    assert rr.reality_run(str(proj), [target], python=sys.executable) == 3


def test_a_missing_env_file_is_flagged(tmp_path, capsys):
    proj = _project(tmp_path)
    (proj / ".env").unlink()
    target = _script(tmp_path, "pass\n")
    rr.reality_run(str(proj), [target], python=sys.executable)
    assert "no .env" in capsys.readouterr().out


def test_options_after_the_target_are_honored(tmp_path, monkeypatch):
    """`reality_run.py <target> --project X --code Y` once silently ignored both
    options, and ran the wrong project with no credentials."""
    seen = {}
    monkeypatch.setattr(rr, "reality_run",
                        lambda project, argv, code=None, use_env=True:
                        seen.update(project=project, argv=argv, code=code) or 0)
    monkeypatch.setattr(sys, "argv", ["reality_run.py", "briefing",
                                      "--project", str(tmp_path / "P"),
                                      "--code", str(tmp_path / "C")])
    assert rr.main() == 0
    assert seen["project"] == str(tmp_path / "P")
    assert seen["code"] == str(tmp_path / "C")
    assert seen["argv"][0] == str(tmp_path / "C" / "gold_briefing.py")
