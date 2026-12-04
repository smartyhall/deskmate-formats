# Emulator desktop arrangement utility: preliminary requirements

Status: **requirements note only, deliberately not implemented**, and not scheduled
by this campaign. The operator proposed the utility during the concurrent emulator
laboratory 004 campaign; this page records what it would have to do so that a later
campaign can scope it without re-deriving the constraints. Nothing here is an
authorization to launch emulators, change window focus on a shared desktop, or
introduce host input injection.

## 1. Purpose

Arrange several emulator windows on one Windows desktop as they appear, using a
dynamic Fibonacci (spiral) tiling rather than a fixed grid, so that a campaign
running three to six guests keeps a usable view of all of them without manual window
management. The first targets are 86Box and VICE; the design should not be specific
to either emulator's internals.

This is a desktop arrangement utility. It is **not** a window manager, a session
manager, a scheduler, or a substitute for the [resource ownership
model](emulator-resource-ownership.md): it must never start, stop, focus-drive or
otherwise control an emulator.

## 2. Window identification

- Enumerate top-level windows by process identity, not by guessing from geometry. A
  candidate window belongs to a known emulator process, which the utility matches
  against the campaign's recorded process identity where one exists.
- 86Box windows are Qt top-level windows titled `<machine> - 86Box <version>`; the
  measured instance titles in this laboratory were `c1 - 86Box 7.0` and similar. The
  title prefix is the operator's machine name, so it is evidence, not protocol.
- VICE windows vary by emulator model and version (`x64`, `x64sc`, `xvic`, …). The
  utility must read the actual title and class it finds rather than a table of
  expected strings, and must tolerate an unknown emulator by leaving its window
  alone.
- A window that cannot be attributed to a known process is never moved. Two windows
  of one process are ambiguous unless the process exposes a further identifier, and
  the utility must report that ambiguity rather than pick one.

## 3. Window-event notifications

- React to window creation, destruction, show/hide and geometry changes rather than
  polling the desktop. Polling is the fallback only, at a bounded interval, and must
  not be the primary source.
- Debounce: a single layout pass per settled event burst, because a window reports
  several events while it is being created or restored.
- Suppress feedback: the utility's own `SetWindowPos` calls produce location-change
  events. It must recognise and ignore its own moves, or the arrangement will
  oscillate.
- Leave the desktop unchanged while a window is mid-resize by the operator, and do
  not fight a maximized or minimized window.

## 4. Aspect-ratio preservation

- Each emulator has a native frame geometry that changes with the guest video mode.
  The window must keep that frame's aspect ratio within a stated tolerance, with
  letterboxing rather than stretching.
- Prefer whole-pixel integer scaling where the layout allows it; report the scale
  actually chosen, since a fractional scale blurs text-mode output.
- Geometry source of truth: the emulator's own reported frame size where it exposes
  one (86Box reports it over its automation socket; the utility must not require the
  socket to arrange a window, only to refine the aspect), plus the window's client
  rectangle. Native framebuffer capture is explicitly **not** the source: layout
  must work when the guest is held, paused or black, and must not add capture load.
- A guest video-mode change is a re-layout trigger, not a reason to resize the window
  arbitrarily; keep the assigned tile and adjust within it.

## 5. RDP and session behaviour

- The utility runs in the interactive session; it must not require service session 0
  and must not move windows of another session.
- On an RDP connect or disconnect the desktop size and DPI can change. The utility
  should recompute the work area on session change, and must not treat the resulting
  geometry change as operator intent.
- Where the disconnected session has no window station to lay out, the utility must
  become idle rather than fail repeatedly or queue moves that apply on reconnect.
- Multi-monitor work areas: arrange within one named monitor, never across a monitor
  boundary unless the operator asks for it, and record which monitor was used.

## 6. Focus preservation

- Never call activation. Moves use `SWP_NOACTIVATE` (and no z-order changes unless
  requested), so a guest that currently has keyboard focus keeps it.
- The existing laboratory convention that 86Box runs with `kbd_req_capture = 0` and
  socket input must keep working: an arrangement pass must not cause a capture gate
  to engage, and must not send input to any guest.
- The operator's own foreground window must be unchanged after a pass; that is a
  testable assertion, not an aspiration.

## 7. Layout model

- Fibonacci/spiral tiling: successive windows take geometrically decreasing shares
  along a rotating axis. The exact curve is an operator choice; the requirements are
  that the assignment is deterministic for a given set of windows, that adding a
  window does not reshuffle every existing tile gratuitously, and that removal
  reflows predictably.
- Identity for assignment is the campaign and instance identity, not the window
  handle, so a restart reuses the same tile. Persist the assignment outside Git.
- Bounded work: a fixed maximum number of managed windows, a bounded arrange
  duration, and a refusal to arrange when the work area is too small to keep every
  frame above a minimum readable size. Report that refusal instead of producing
  unusable tiles.
- An explicit "restore" operation returns every managed window to the geometry it
  had before the utility touched it.

## 8. Safety and non-goals

- No host mouse or keyboard injection, no focus stealing, no synthetic clicks, and
  no closing or terminating an emulator.
- No emulator source modification and no dependency on a patched build.
- No interaction with the lab registry's leases: the utility arranges windows; it
  does not claim, renew or release resources, and it must not infer ownership from
  window presence.
- Cooperative only: a window it cannot attribute is left alone.

## 9. Open questions for a future campaign

1. Whether the utility should be a standalone tool, a mode of the laboratory CLI, or
   a separate repository component under the [preservation
   roadmap](../preservation-roadmap.md).
2. Whether VICE exposes a reliable per-window identity beyond its title, and how much
   per-emulator code that requires.
3. Whether whole-pixel scaling is achievable for 86Box's 720×400 and 640×480 frames
   at the laboratory's current desktop resolution.
4. How an arrangement survives an RDP reconnect in practice, measured rather than
   assumed.
5. Whether a spiral layout is actually more useful than a fixed grid for three to six
   guests; the operator's proposal should be compared against the simple alternative
   before any implementation.

## 10. Acceptance sketch

A future implementation is qualified when, on a desktop with at least three emulator
windows from two campaigns: every attributable window is placed inside one work area
without overlap; each frame keeps its aspect ratio within the stated tolerance; the
operator's foreground window and each guest's keyboard capture state are unchanged;
no guest receives input; a fourth window appearing reflows deterministically; and
"restore" returns the original geometry. Measurement must be native, with the window
geometry and foreground handle recorded before and after a pass.
