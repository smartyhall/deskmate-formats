# Why the fixed launcher defect recurred — identity investigation

Telecommunications 008 met the `registry_dir` failure that
[PR #276](concurrent-emulator-laboratory-004.md) corrected and merged, in a campaign
whose recorded base commit already contains the correction. A fixed defect appearing in
a build that is supposed to contain the fix is a provenance question, not a code
question, and this record answers it from the installation itself.

**Verdict: confirmed stale installation.** The installed wheel was built on 2026-12-02
from a source tree pinned before the fix commit; its modules are byte-identical to the
tree that predates the fix, and byte-different from the campaign base and current `main`.
There is no entry-point or environment mismatch: the entry point, its interpreter and
its module locations are the expected ones.

**Status of that finding on 2026-12-08.** It is historical. When this correction
re-read the installation, all four `lab` modules matched `origin/main` and this
campaign's head byte for byte (§3.9). This campaign did **not** perform that change,
and it did not request it: the replacement wheel names a `labmaint-001` temporary
directory. The diagnosis below stands as the explanation of the 2026-12-07 failure; it
no longer describes the current installation, and nothing here should be read as
qualifying the maintenance campaign's work.

Everything below was obtained read-only. No emulator was launched, no reservation was
taken or released, no file in the installation or registry was modified, and the failed
launch was **not** reproduced. The analysis is of the installed bytes, the retained
wheel, the repository history and one import of the installed package to read its
identity.

## 1. The observation under investigation

`deskmate-lab launch` raised:

```
TypeError: expected str, bytes or os.PathLike object, not NoneType
```

raised inside `deskmate_formats.lab.launch.launch()` at the launcher command's
`"--lab-registry", str(Path(registry_dir))`, **after** `registry.mark_instance(...,
"starting", ...)`. The instance therefore could not be launched (only `reserved` is
accepted) and could not be shut down (no process identity existed), which is how this
campaign arrived at the attestation problem recorded in
[the ownership incident record](../evidence/telecom-008-ownership-incidents.json).

The same campaign's source at base `c4c9542` contains, at the top of `launch()`:

```python
if registry_dir is None:
    registry_dir = resources.default_registry()
```

so the code path that raised does not exist in the source the campaign recorded.

## 2. Method

Seven read-only observations, each recorded below with its result:

1. resolve `deskmate-lab` on `PATH` (`shutil.which`, and a `PATH` scan for other copies);
2. read the console-script launcher's embedded interpreter path;
3. read the installed distribution version and provenance (`direct_url.json`);
4. resolve the installed modules and digest them (`importlib.util.find_spec`, SHA-256);
5. compare those digests with the same files at the campaign base, current `main`, the
   PR #276 branch head and the merges either side of it (`git show <commit>:<path>`);
6. read the installed `launch()` source and test for the correction's presence;
7. digest the retained wheel and the same modules inside it.

## 3. Findings

### 3.1 Entry point and interpreter

| Item | Value |
| --- | --- |
| Resolved entry point | the console-script launcher `deskmate-lab.EXE` in the per-user CPython 3.13 `Scripts` directory (SHA-256 `b1f94b5f…834b4f9`) |
| Other `deskmate-lab` copies on `PATH` | none; exactly one `Scripts` directory contributes |
| Interpreter embedded in the entry point | that installation's own `python.exe`, in its installation root |
| Interpreter version | CPython 3.13.17 |

The entry point is the expected one and points at the installation it sits in. A second
interpreter or a shadowing script earlier on `PATH` would have been an entry-point
mismatch; there is none.

### 3.2 Installed distribution and module identity

| Item | Value |
| --- | --- |
| Distribution | `deskmate_formats`, version `0.1.0.dev0` |
| dist-info | `…\Lib\site-packages\deskmate_formats-0.1.0.dev0.dist-info` |
| Installed layout | a real tree under `Lib\site-packages` (not an editable install; no `.pth` or finder points elsewhere) |
| Installed `…/lab/launch.py` | SHA-256 `cc8fde600c5ac8dbbea61ce2753c0a4a21c9a4ffb9cedf5b8cdb853cde23ae49` (20,344 bytes) |
| Installed `…/lab/launcher.py` | SHA-256 `cc8699da72bcdfd97213205fff3377f0b4301dd844d3026ac0328947546c987e` |
| Installed `…/lab/resources.py` | SHA-256 `ff5cc2aed42367af694d52d712992c481254fbae8ccbcb0b2b1355a803df4cec` |
| Installed `…/lab/cli.py` | SHA-256 `8bd8722b9552f526e36c2d585c5b79ab77b708ab1bc028a5012db5778b0f3607` |

### 3.3 Wheel provenance

`direct_url.json` names the artifact that was installed:

```
url:  file:///…/.freebuff/worktrees/a7b84722/deskmate-formats/dist/deskmate_formats-0.1.0.dev0-py3-none-any.whl
hash: sha256=88dfbbb139a7d9a55798986964049622ba75c83b045347c9c0d518dd8499bdba
```

(The `url` is recorded here with its host prefix elided; the private locator stays
outside Git. The worktree name `a7b84722` identifies the source tree, and the archive
hash identifies the artifact.)

That wheel is still present, its file digest matches the recorded hash, and the
`launch.py` and `launcher.py` inside it digest to exactly the installed values above.
The installed bytes are the wheel's bytes; nothing has replaced them since installation
(the `site-packages` tree is dated 2026-12-02 04:17).

### 3.4 Source identities across the relevant commits

| Commit | Date | `launch.py` | `launcher.py` | Correction present |
| --- | --- | --- | --- | --- |
| `bd0198b` — merge before #276 | 2026-12-02 | `cc8fde60…` | `cc8699da…` | no |
| `9250a56` — #276 branch head when the wheel was built | 2026-12-02 | `cc8fde60…` | `cc8699da…` | no |
| `63d0de8` — #276 branch head, fix committed | 2026-12-03 | `e8b09adb…` | `ac3e46e0…` | yes |
| `c4c9542` — **campaign base** (PR #275 merge) | 2026-12-04 | `e8b09adb…` | `ac3e46e0…` | yes |
| `552e9dc` — current `main` | 2026-12-08 | `e8b09adb…` | `ac3e46e0…` | yes |

The campaign base and current `main` are identical for both modules, so nothing about
the campaign's base is in question. The installed pair matches `bd0198b`/`9250a56`
exactly.

### 3.5 Does the installed controller carry the default-registry resolution?

No. Reading the installed `launch()` source:

- `"registry_dir = resources.default_registry()"` does not appear;
- the `Path(None)` explanatory comment does not appear;
- `'"--lab-registry", str(Path(registry_dir))'` does appear, unchanged, at the same
  place — which is the raising expression.

A diff of the installed `launch.py` against the campaign base shows exactly one hunk:
the seven lines of the correction are absent. The installed `launcher.py` differs by the
two changes #276 also made (the readiness retry tuple and its comment), so the whole
installed pair is one merge behind.

### 3.6 The workaround's origin

`tools/86box_launch.py` at the campaign base (SHA-256 `bf0bc3bc…559176f`, 234 lines) is
**not** the module the wheel installs and not a shim around it:

- it imports the standalone `86box_client` module rather than
  `deskmate_formats.automation.client`;
- it defines its own `command()` and spawn sequence rather than delegating to
  `deskmate_formats.lab.launcher`;
- it contains **no** reference to `--lab-registry`, a reservation, or the registry at all.

It is the legacy compatibility entry point that predates the package launcher, and the
ownership specification places it outside the registry's enforcement boundary. So the
workaround did not bypass a broken function inside the reviewed implementation — it
substituted a different implementation, which is why the launch succeeded while the
registry still held no process identity for either station.

### 3.7 Independent corroboration from the portable suite

The repository's portable tests run against the **installed** package, so they are an
independent probe of the same question. Run as documented
(`python -m unittest discover -s tests/portable`), `test_lab_cli.py` produced two
failures on this host and fifteen passes:

| Test | Result on the installed package | Result with `PYTHONPATH` set to the worktree's `src` |
| --- | --- | --- |
| `test_launch_resolves_the_default_registry_for_the_launcher_command` | **ERROR** — raises at `launch.py:216`, the `str(Path(registry_dir))` expression | passes |
| `test_readiness_retries_a_transient_transport_timeout` | **ERROR** — the readiness wait is not retried | passes |
| the other thirteen | pass | pass |

The two failures are precisely the two corrections #276 merged, and they disappear
when the same tests import the same source. That correspondence is stronger evidence
than any single digest comparison: the stale installation is not merely older, it
fails the repository's own regressions for the fix.

No test was modified to make this pass, and the failures are not a defect in the
reviewed source — they are the finding.

### 3.8 Why a matching version string proves nothing

Both the installed package and the campaign base report `0.1.0.dev0`. A version check
therefore cannot distinguish them, and a campaign that recorded "the package is at the
version the repository declares" would have been wrong here while looking correct. Only
the module digests and the wheel hash separate the two.

### 3.9 The installation changed during this correction — observed, not performed

Re-reading the same four modules on 2026-12-08, read-only, gave different digests from
§3.2. They now equal the reviewed source at `origin/main` and at this campaign's head:

| Installed module | 2026-12-07 install (§3.2) | 2026-12-08 read | `origin/main` and this head |
| --- | --- | --- | --- |
| `lab/launch.py` | `cc8fde60…cde23ae49` | `e8b09adb…928cdf5921` | identical |
| `lab/launcher.py` | `cc8699da…47546c987e` | `ac3e46e0…7949bddf3` | identical |
| `lab/resources.py` | `ff5cc2ae…5a803df4cec` | `bae98720…57e22b1784` | identical |
| `lab/cli.py` | `8bd8722b…778b0f3607` | `8bd8722b…778b0f3607` | identical |

The distribution's `direct_url.json` now names a wheel built from a
`…/Temp/labmaint-001/dist/deskmate_formats-0.1.0.dev0-py3-none-any.whl` path, archive
hash `697e8e78…f02ed0bb4e`, replacing the `a7b84722` wheel of §3.3. **This campaign did
not reinstall, repair or modify anything.** The change is recorded because a stale
record is the defect this document exists to prevent, and because the portable probe of
§3.7 now answers differently: `test_lab_cli.py` passed 15 of 15 against the installed
package in this correction, where it passed 13 of 15 on 2026-12-07.

Two limits apply to this observation. It is a digest comparison of four files, not a
qualification of the installation or of the maintenance campaign that produced it; and
it does not by itself authorize a native session, which still needs the operator
disposition, re-established resource ownership and a separate resumption.

## 4. Cause, stated once

A wheel was built at 2026-12-02 04:17 from worktree `a7b84722`, on
`freebuff/concurrent-86box-resource-ownership-model` at `9250a56` — the PR #276 branch
**before** its correction commit `63d0de8` (2026-12-03). That wheel was installed into
the shared CPython 3.13 site-packages and never updated. Every later campaign that used
the installed `deskmate-lab` ran the pre-fix `launch()`.

Telecommunications 008 is therefore not a recurrence of a defect and not evidence that
#276's fix failed. It is a stale installation.

## 5. Remediation procedure — for operator approval, not executed

**Superseded in part, and kept for the record.** Nothing in this procedure was run by
this campaign. On 2026-12-08 the installation already carried the reviewed modules
(§3.9), so the update steps are no longer needed for `launch.py`, `launcher.py`,
`resources.py` or `cli.py`. The verification and rollback steps below remain the
correct way to check any installation, and the operator still decides whether the
maintenance campaign's replacement is accepted as the qualification. Keeping the
procedure is deliberate: a future stale wheel would need exactly this sequence.

It is deliberately scoped so it cannot disturb another campaign: it touches only the
installed package, takes no reservation, and stops before any emulator operation.

**Target.** The single installation resolved in §3.1 — CPython 3.13.17's per-user
root, whose `Scripts` and `Lib\site-packages` hold the entry point and modules
identified there. No other interpreter or `site-packages` is in scope, and no
per-campaign virtual environment is created by this step.

**Prerequisites.**

1. A clean worktree at a reviewed commit on `main` (currently `552e9dc`, whose `lab`
   modules digest to `e8b09adb…` / `ac3e46e0…`), with no uncommitted source changes.
2. Confirmation that no campaign currently holds a `starting` or `uncertain` instance
   launched through the installed package, so no in-flight launch is replaced
   mid-attempt. Read that from the registry status, not from a conversation.
3. An operator decision on whether the shared installation is updated now or at a quiet
   boundary. Replacing modules under a running launch is the one way this step could
   disturb another campaign.

**Update from reviewed source.**

1. Build the wheel from the reviewed commit in that worktree
   (`python -m build --wheel`), and record its SHA-256.
2. Install it with the same interpreter that owns the entry point, without resolving
   dependencies from the network (`python -m pip install --no-deps --force-reinstall
   <wheel>`), so the environment keeps its existing dependency set.
3. Do **not** edit files under `Lib\site-packages` by hand, and do not copy individual
   modules from a checkout: that is how an installation and a source tree come to
   disagree silently.

**Verify the installed identities.**

1. Digest `Lib\site-packages\deskmate_formats\lab\launch.py`,
   `…\launcher.py`, `…\resources.py` and `…\cli.py`, and require them to equal the same
   files at the reviewed commit (`git show <commit>:src/...` | SHA-256).
2. Run the package's own identity report — `deskmate-lab launcher` — and require the
   reported module file to be the `site-packages` path and its digest to match step 1.
3. Confirm `direct_url.json` now names the wheel just built, and that the distribution
   version still reads `0.1.0.dev0` (it will; see §3.7, which is why this check is not
   the evidence).
4. Read the installed `launch()` source once and confirm the default-registry resolution
   is present at the top of the function.

**Qualify the corrected entry point without disturbing another campaign.**

1. Run the portable suite for the lab CLI — in particular
   `tests/portable/test_lab_cli.py::…test_launch_resolves_the_default_registry_for_the_launcher_command`,
   which asserts the value passed to `--lab-registry` — against the installed package.
   That test needs no emulator, no reservation and no host resource.
2. Do **not** reproduce the original failure by launching an emulator: the failure is
   established by the absence of the resolution in the installed bytes (§3.5), and a
   live reproduction would require a reservation this investigation is not authorized
   to take.
3. The first campaign that launches afterwards is the operational qualification. It
   should record the installed digests in its own handoff, so that the next stale
   installation is visible as a digest change rather than as a mysterious defect.

**Rollback.** Keep the replaced wheel and the previous wheel's hash; reinstalling the
earlier wheel restores the previous state exactly. Because the change is a wheel
replace, rollback needs no source edit and no registry write.

## 6. Prevention: make identity a precondition, not an assumption

The three mechanisms that would have caught this before a reservation existed:

1. **Preflight identity check.** Before `lab reserve`, a campaign's runner calls
   `deskmate-lab launcher` and compares the reported `sha256` for
   `deskmate_formats.lab.launcher` **and** the digest of `lab/launch.py` against the
   digests of its own base commit. A mismatch stops the campaign before any resource is
   claimed, and the mismatch is recorded as an installation finding rather than as a
   launch failure.
2. **No fallback path.** The runner refuses to start a station by any mechanism other
   than the registry-managed one. This campaign's scripts imported
   `tools/86box_launch.py` as a fallback; that code path should not exist in a
   registry-managed campaign, because a working fallback converts a provenance failure
   into a silent substitution.
3. **A pending verification task.** The ownership specification already asks that an
   installed wheel's ability to invoke the launcher be demonstrated rather than assumed
   (`deskmate-lab launcher`). A periodic, read-only identity record in campaign handoffs
   would make drift visible while it is still harmless.
