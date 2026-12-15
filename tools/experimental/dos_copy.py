"""DOS file replacement without blind confirmation keystrokes.

The laboratory's MS-DOS 5.00 base overwrites an existing destination without
asking, so a ``Y`` sent after ``COPY`` becomes an extra command at the DOS
prompt. Later DOS versions can prompt before overwriting, where a blind ``Y``
could answer the wrong prompt. This shared procedure avoids both cases with
only built-in DOS commands:

1. Delete the destination if it exists.
2. If it still exists, print a failure marker and do not run ``COPY``.
3. Otherwise run ``COPY`` only when the destination is absent.
4. Print an explicit marker for the resulting destination state.

Success is confirmed in-session by the exact success marker line and later by
an independent byte comparison of the stopped image. The caller remains
responsible for loading the source floppy before the sequence starts.
"""
from __future__ import annotations

import re

COPY_PREFIX = 'DESKMATE-COPY'
_TAG = re.compile(r'[A-Za-z0-9_-]{1,16}')
_FORBIDDEN_PATH = set('\r\n\x00*?&|<>^')


def _validate_path(path, role):
    if not isinstance(path, str) or not path:
        raise ValueError(f'{role} must be a non-empty DOS path')
    if any(char in _FORBIDDEN_PATH for char in path):
        raise ValueError(f'{role} contains a DOS wildcard, separator or control character')
    if path[0].isspace() or path[-1].isspace():
        raise ValueError(f'{role} must not have surrounding whitespace')
    return path


def markers(tag=None):
    """Return the exact output lines that identify one replacement attempt."""
    if tag is None:
        suffix = ''
    else:
        if not isinstance(tag, str) or not _TAG.fullmatch(tag):
            raise ValueError('tag must contain 1-16 ASCII letters, digits, underscore or hyphen')
        suffix = '-' + tag.upper()
    base = COPY_PREFIX + suffix
    return {'ok': base + '-OK', 'missing': base + '-MISSING',
            'delete_failed': base + '-DELETE-FAILED'}


def replace_commands(source, destination, *, tag=None):
    """Return the built-in DOS commands for a confirmation-free replacement."""
    source = _validate_path(source, 'source')
    destination = _validate_path(destination, 'destination')
    if source.casefold() == destination.casefold():
        raise ValueError('source and destination must be different files')
    names = markers(tag)
    return [
        f'IF EXIST {destination} DEL {destination}',
        f'IF EXIST {destination} ECHO {names["delete_failed"]}',
        f'IF NOT EXIST {destination} COPY {source} {destination}',
        f'IF NOT EXIST {destination} ECHO {names["missing"]}',
        f'IF EXIST {destination} ECHO {names["ok"]}',
    ]


def replace_actions(source, destination, *, tag=None, command_step_ms=600,
                    copy_step_ms=5000, settle_ms=1200, shot=None):
    """Return standard script actions for the shared replacement procedure.

    The tuples use only ``type``, ``step`` and optional ``shot`` actions, which
    every Filer and DIALOG-INPUT campaign replay loop already handles. The
    COPY line gets a longer step because floppy I/O outlasts the short command
    delay; typing the next line during COPY can overflow the small BIOS
    keyboard buffer and corrupt that command.
    """
    if type(command_step_ms) is not int or command_step_ms < 0:
        raise ValueError('command_step_ms must be a non-negative integer')
    if type(copy_step_ms) is not int or copy_step_ms < 0:
        raise ValueError('copy_step_ms must be a non-negative integer')
    if type(settle_ms) is not int or settle_ms < 0:
        raise ValueError('settle_ms must be a non-negative integer')
    actions = []
    for command in replace_commands(source, destination, tag=tag):
        actions.append(('type', command + '\n'))
        delay = copy_step_ms if ' COPY ' in command else command_step_ms
        actions.append(('step', delay))
    if settle_ms:
        actions.append(('step', settle_ms))
    if shot is not None:
        actions.append(('shot', shot))
    return actions


def copy_check(lines, *, tag=None):
    """Check exact marker lines from ``Client.text()['lines']`` for one copy."""
    names = markers(tag)
    visible = {str(line).strip() for line in lines}
    present = sorted(visible & set(names.values()))
    problems = []
    if names['ok'] not in visible:
        problems.append(f'missing success marker {names["ok"]}')
    for key in ('delete_failed', 'missing'):
        if names[key] in visible:
            problems.append(f'saw failure marker {names[key]}')
    if 'Bad command or file name' in visible:
        problems.append('DOS reported a bad command or file name')
    return {'ok': not problems, 'problems': problems, 'markers': present}


def copy_succeeded(lines, *, tag=None):
    """True when the exact markers show a successful replacement."""
    return copy_check(lines, tag=tag)['ok']
