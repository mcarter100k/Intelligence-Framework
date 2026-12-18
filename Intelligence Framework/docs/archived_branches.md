# Archived branches (clean-up of 17 Dec 2026)

The owner asked to clean up the branches and pull out anything important first
("Let's make sure we're cleaning up the branches. If we need to go in there and
pull out important things, let's make sure we do that.").

Thirteen branches had never been merged. Each one was **labelled with a git tag
before it was deleted**, so every commit is still in the repository. Nothing was
lost. Bring one back with:

```
git -C /Users/quis branch <branch name> archive/<tag name>
```

The one piece of work that existed only on disk, the owner's **Call 3** (14 Dec,
"i like the sell right now on Gold") and the Mon 14 Dec status of Calls 1 and 2,
was saved first. It is now in `markups/gold_forward_calls.md`, and a copy of the
original change is in `~/intel_study_archives/branch_cleanup_2026-12-17/`.

| Tag | What it holds | Worth bringing back? |
|---|---|---|
| `archive/feat-gold-arrival` | A built live alert: ARRIVAL when price reaches a watched level, LEVEL BREAK when it breaks one (30 Nov; 586 lines of tests) | **Building block** for the setup watcher. Written before the 10 Dec gold-only rewrite, so it needs rework and review |
| `archive/feat-briefing-cc1` | The same alert, plus visits and base rates under each level in the BRIEFING (30 Nov) | Same as above |
| `archive/feat-release-warning` | A built warning 30 minutes before each high-impact US release (21 Nov; 52 tests, 22 of 22 planted faults caught) | **Building block** for "big news coming". Needs rework and review |
| `archive/feat-gold-live-hardening` | Spec draft LH-1: a daily ledger backup and a calendar retry (8 Dec, revised after review) | Yes: there is still no ledger backup |
| `archive/feat-gold-90day-review` | The 90-day review of three entry types with Fibonacci targets, 440 trades, hindsight only (1 Dec) | Record only. Its numbers are in no log on main |
| `archive/feat-gold-case-nov-short` | The 9–19 Nov short taken apart, plus a team brief (1 Dec) | Record only |
| `archive/feat-gold-quiet-range` | Spec draft QRB-1: R60's quiet-range lead re-cut on the past only (9 Dec) | Not now. Quiet-range breaks found no survivor in R65 |
| `archive/feat-gold-spike-alert-spec` | Spec draft GSA-1, a spike alert (19 Nov), never signed off | Not now |
| `archive/feat-gold-spike-fade-spec` | Spec draft GSF-1, a spike fade (19 Nov), never signed off | Not now. Snap-back rules found no survivor in R65 |
| `archive/feat-latest-view-spec` | Spec draft, a latest-briefing view (9 Sep) | No |
| `archive/feat-decision-reasoning` | The old decision display, fuel gauge and session clock (15 Oct) | No. Built on modules removed on 10 Dec |
| `archive/chore-protected-hygiene` | Comment and dead-code clean-up of the old protected modules (17 Oct) | No. Those modules were removed on 10 Dec |
| `archive/calls-gold-call-3` | The worktree that held Call 3 (its commit is already on main) | No; its unsaved text was moved first |

**How it was checked** (17 Dec 2026):
- Each tag was compared with its branch's last commit before the branch was deleted: 13 of 13 matched.
- One tag (`archive/feat-gold-arrival`) was restored as a test branch. It showed the same 11 files and 1,448 added lines as before, and was then removed.
- The nine worktrees were checked for unsaved and ignored files first. Only `gold-call-3` had one: the Call 3 text, saved as described above.
- The text was compared byte for byte before that worktree was removed.
- No branch existed on GitHub. Only `main` is there, so nothing remote was touched.
- The tags are local only. They have not been pushed.
