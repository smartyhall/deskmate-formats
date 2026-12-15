"""DOS file replacement without blind confirmation keystrokes.

The laboratory's MS-DOS 5.00 base overwrites an existing destination without
asking, so a ``Y`` sent after ``COPY`` becomes an extra command at the DOS
prompt. Later DOS versions can prompt before overwriting, where a blind ``Y``
could answer the wrong prompt. This shared procedure avoids both cases and
fail-closed checks:

1. Write a tagged attempt BEGIN marker to the status file ``C:\\D.TXT``.
2. Report a missing source to the status file without deleting the
   destination.
3. Delete the destination if the source exists.
4. Report delete failure or an unsuccessful COPY explicitly.
5. Run the standard DOS ``FC.EXE /B`` byte comparison and record success only
   when it returns ERRORLEVEL 0.
6. Append the matching END marker, clear the screen, and TYPE the status file.

Every marker is tagged. The status file keeps the BEGIN-to-END block compact
on the 25-line text screen even when command echoes scroll. ``copy_check``
accepts only the exact BEGIN-to-END block for the requested tag, ignores
stale markers outside that block, and rejects missing, ambiguous,
unsuccessful or incomplete attempts. ``replace_actions`` appends a
``('copycheck', tag, label)`` action after the optional screenshot, and
``verify_copy`` checks that block from the live client and raises before the
replay loop can run any later guest action. The caller must still extract the
stopped image and compare its SHA-256 independently; markers are an in-session
guard, not proof of byte identity.

The caller remains responsible for loading the source floppy before the
sequence starts. ``FC.EXE`` must be present at ``C:\\DOS\\FC.EXE`` in the
laboratory base; if it is absent, the attempt fails closed with the
``COMPARE-UNAVAILABLE`` marker.
"""
from __future__ import annotations

import re

COPY_PREFIX = 'DESKMATE-COPY'
FC = r'C:\DOS\FC.EXE'
STATUS_FILE = r'C:\D.TXT'
MAX_COMMAND_LENGTH = 126
_TAG = re.compile(r'[A-Za-z0-9_-]{1,16}')
_FORBIDDEN_PATH = set('\r\n\x00*?&|<>^')
_ERROR_TEXT = (
    'Bad command or file name',
    'File not found',
    'Insufficient disk space',
    '0 file(s) copied',
    'Write fault',
    'General failure',
    'Access denied',
    'Sharing violation',
)


def _validate_path(path, role):
    if not isinstance(path, str) or not path:
        raise ValueError(f'{role} must be a non-empty DOS path')
    if any(char in _FORBIDDEN_PATH for char in path):
        raise ValueError(f'{role} contains a DOS wildcard, separator or control character')
    if path[0].isspace() or path[-1].isspace():
        raise ValueError(f'{role} must not have surrounding whitespace')
    return path


def _validate_tag(tag):
    if not isinstance(tag, str) or not _TAG.fullmatch(tag):
        raise ValueError('tag must contain 1-16 ASCII letters, digits, underscore or hyphen')
    return tag.upper()


def markers(tag):
    """Return the exact output lines that identify one tagged copy attempt."""
    suffix = '-' + _validate_tag(tag)
    base = COPY_PREFIX + suffix
    return {
        'begin': base + '-BEGIN',
        'ok': base + '-OK',
        'source_missing': base + '-SOURCE-MISSING',
        'delete_failed': base + '-DELETE-FAILED',
        'copy_failed': base + '-COPY-FAILED',
        'compare_failed': base + '-COMPARE-FAILED',
        'compare_unavailable': base + '-COMPARE-UNAVAILABLE',
        'end': base + '-END',
    }


def replace_commands(source, destination, *, tag):
    """Return the confirmation-free DOS commands for a guarded replacement."""
    source = _validate_path(source, 'source')
    destination = _validate_path(destination, 'destination')
    if source.casefold() == destination.casefold():
        raise ValueError('source and destination must be different files')
    names = markers(tag)
    commands = [
        f'ECHO {names["begin"]} > {STATUS_FILE}',
        f'IF NOT EXIST {source} ECHO {names["source_missing"]} >> {STATUS_FILE}',
        f'IF EXIST {source} IF EXIST {destination} DEL {destination}',
        f'IF EXIST {destination} ECHO {names["delete_failed"]} >> {STATUS_FILE}',
        f'IF EXIST {source} IF NOT EXIST {destination} COPY {source} {destination}',
        f'IF EXIST {source} IF NOT EXIST {destination} ECHO {names["copy_failed"]} >> {STATUS_FILE}',
        f'IF NOT EXIST {FC} ECHO {names["compare_unavailable"]} >> {STATUS_FILE}',
        f'{FC} /B {source} {destination} > NUL',
        f'IF ERRORLEVEL 1 ECHO {names["compare_failed"]} >> {STATUS_FILE}',
        f'IF NOT ERRORLEVEL 1 ECHO {names["ok"]} >> {STATUS_FILE}',
        f'ECHO {names["end"]} >> {STATUS_FILE}',
        'CLS',
        f'TYPE {STATUS_FILE}',
    ]
    for command in commands:
        if len(command) > MAX_COMMAND_LENGTH:
            raise ValueError(
                'DOS command line exceeds 126 characters; shorten the paths or tag: '
                + command[:60])
    return commands


def replace_actions(source, destination, *, tag, command_step_ms=600,
                    copy_step_ms=5000, settle_ms=1200, shot=None,
                    check_label='copy-verified'):
    """Return standard script actions for the shared replacement procedure.

    The tuples use ``type``, ``step``, optional ``shot`` and a final
    ``copycheck`` action. Every migrated replay loop must handle
    ``copycheck`` with :func:`verify_copy` so an unsuccessful copy stops the
    loop before any later guest action. Commands that touch the source
    floppy, COPY and FC.EXE get a longer step because floppy I/O outlasts the
    short command delay; typing the next line during floppy access can
    overflow the small BIOS keyboard buffer and corrupt that command.
    """
    if type(command_step_ms) is not int or command_step_ms < 0:
        raise ValueError('command_step_ms must be a non-negative integer')
    if type(copy_step_ms) is not int or copy_step_ms < 0:
        raise ValueError('copy_step_ms must be a non-negative integer')
    if type(settle_ms) is not int or settle_ms < 0:
        raise ValueError('settle_ms must be a non-negative integer')
    if not isinstance(check_label, str) or not check_label.strip():
        raise ValueError('check_label must be a non-empty string')
    actions = []
    for command in replace_commands(source, destination, tag=tag):
        actions.append(('type', command + '\n'))
        # Any command that touches the source floppy can hold the guest long
        # enough to fill the BIOS keyboard buffer while the next line is typed.
        touches_source = (source in command or ' COPY ' in command
                          or 'FC.EXE /B' in command)
        actions.append(('step', copy_step_ms if touches_source else command_step_ms))
    if settle_ms:
        actions.append(('step', settle_ms))
    if shot is not None:
        actions.append(('shot', shot))
    # Keep verification in the shared procedure so migrated loops cannot
    # proceed to subsequent guest actions after a failed or incomplete copy.
    actions.append(('copycheck', tag, check_label))
    return actions


def copy_check(lines, *, tag):
    """Check one tagged BEGIN-to-END attempt block from ``Client.text()['lines']``.

    Markers outside the current tag's block are stale and do not satisfy the
    check. A missing or duplicate block is rejected, so a reused tag cannot
    borrow an earlier success marker.
    """
    names = markers(tag)
    visible = [str(line).strip() for line in lines]
    problems = []
    begins = [index for index, line in enumerate(visible) if line == names['begin']]
    ends = [index for index, line in enumerate(visible) if line == names['end']]
    if not begins:
        problems.append(f'missing attempt begin marker {names["begin"]}')
    elif len(begins) > 1:
        problems.append(f'duplicate attempt begin marker {names["begin"]}')
    if not ends:
        problems.append(f'missing attempt end marker {names["end"]}')
    elif len(ends) > 1:
        problems.append(f'duplicate attempt end marker {names["end"]}')
    block = []
    if len(begins) == 1 and len(ends) == 1:
        if ends[0] <= begins[0]:
            problems.append('attempt end marker precedes the begin marker')
        else:
            block = visible[begins[0] + 1:ends[0]]
    if names['ok'] not in block:
        problems.append(f'missing success marker {names["ok"]}')
    elif block.count(names['ok']) > 1:
        problems.append(f'duplicate success marker {names["ok"]}')
    for key in ('source_missing', 'delete_failed', 'copy_failed',
                'compare_failed', 'compare_unavailable'):
        if names[key] in block:
            problems.append(f'saw failure marker {names[key]}')
    for line in block:
        folded = line.casefold()
        for phrase in _ERROR_TEXT:
            if phrase.casefold() in folded:
                problem = f'DOS reported {phrase}'
                if problem not in problems:
                    problems.append(problem)
    present = sorted({line for line in block
                      if line in set(names.values())})
    return {'ok': not problems, 'problems': problems, 'markers': present}


def verify_copy(client, *, tag, label='copy-verified'):
    """Check the live client's tagged status block and fail closed on error.

    Returns a replay receipt record when the block is valid and raises
    ``RuntimeError`` otherwise. Replay loops call this from their
    ``copycheck`` action before processing any later guest action.
    """
    if not isinstance(label, str) or not label.strip():
        raise ValueError('label must be a non-empty string')
    text = client.text() or {}
    check = copy_check(text.get('lines', []), tag=tag)
    record = {'label': label, 'copy_check': check,
              'ms': client.status()['ms']}
    if not check['ok']:
        raise RuntimeError(f'copy marker check {label} failed: {check}')
    return record


def copy_succeeded(lines, *, tag):
    """True when the tagged attempt block shows a successful replacement."""
    return copy_check(lines, tag=tag)['ok']
