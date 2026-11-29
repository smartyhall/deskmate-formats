"""Compile three functions from the patched source against a synthetic clock and keyboard.

Usage: python check_86box_queue.py path/to/patched/src/automation.c --cc gcc
No ROM, socket, debugger, or emulator executable is used.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile


PRELUDE = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#define KEY_GAP_MS 2
#define USE_GDBSTUB 1
enum { CMD_NONE, CMD_KEYS, CMD_WAIT_QUEUE, CMD_WAIT_TEXT, CMD_WAIT_MEM, CMD_WAIT_SERIAL,
       CMD_WAIT_SOUND, CMD_WAIT_SILENCE };
enum { GDBSTUB_EXEC = 1 };
static int enabled = 1, cmd, key_head, key_count, hard_resets, soft_resets;
static int speed_percent, force_10ms, gdbstub_step = GDBSTUB_EXEC;
static uint64_t emu_ms, cmd_deadline, key_next_ms, key_forwarded, key_dropped, last_reset_ms;
static uint64_t speed_wall_start, speed_emu_start, tsc;
static uint32_t key_generation, key_command_generation;
static struct { int down, scan; } key_queue[64];
static char timed_extra[256];
static int matched, observed[64], calls, reset_on_call;
static const char *reason;
static int plat_get_ticks(void) { return 100; }
static int wait_satisfied(void) { return 0; }
static int aud_wait_done(void) { return 0; }
static void end_timed(int value) { cmd = CMD_NONE; matched = value; reason = 0; }
static void end_timed_stopped(int value, const char *why) { end_timed(value); reason = why; }
void automation_reset(int hard);
static void keyboard_input(int down, int scan)
{
    assert(down == 1 && calls < 64);
    observed[calls++] = scan;
    if (calls == reset_on_call)
        automation_reset(0);
}
'''

CASES = r'''
static void seed(int count)
{
    key_head = calls = 0;
    key_count = count;
    key_forwarded = key_dropped = 0;
    key_next_ms = emu_ms;
    key_command_generation = key_generation;
    cmd = CMD_KEYS;
    reason = 0;
    for (int i = 0; i < count; i++) {
        key_queue[i].down = 1;
        key_queue[i].scan = i + 1;
    }
}
int main(void)
{
    seed(4);
    automation_quantum();
    assert(calls == 1);
    gdbstub_step = 0;
    automation_quantum();
    assert(!strcmp(reason, "debugger") && cmd == CMD_NONE && key_head == 1);
    gdbstub_step = GDBSTUB_EXEC;
    cmd = CMD_WAIT_QUEUE;
    cmd_deadline = emu_ms + 2;
    automation_quantum();
    assert(calls == 1);
    automation_quantum();
    assert(cmd == CMD_NONE && matched == 0 && key_head == 2);
    cmd = CMD_WAIT_QUEUE;
    cmd_deadline = emu_ms + 20;
    while (cmd != CMD_NONE)
        automation_quantum();
    assert(matched == 1 && calls == 4 && key_forwarded == 4 && key_dropped == 0);
    for (int i = 0; i < calls; i++)
        assert(observed[i] == i + 1);

    seed(64);
    automation_quantum();
    automation_reset(1);
    automation_quantum();
    assert(!strcmp(reason, "reset") && key_generation == 1 && hard_resets == 1);
    assert(key_head == key_count && calls == 1 && key_forwarded == 1 && key_dropped == 63);
    assert(!key_pump() && calls == 1);

    seed(3);
    cmd = CMD_WAIT_QUEUE;
    reset_on_call = 1;
    automation_quantum();
    assert(!strcmp(reason, "reset") && soft_resets == 1 && key_generation == 2);
    assert(calls == 1 && key_forwarded == 1 && key_dropped == 2 && key_head == key_count);
    return 0;
}
'''


def function(source, return_type, name):
    start = source.index(f'\n{return_type}\n{name}(') + 1
    end = source.index('\n}\n', start) + 2
    return source[start:end]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('automation_c', type=Path)
    parser.add_argument('--cc', default='cc')
    args = parser.parse_args()
    source = args.automation_c.read_text(encoding='utf-8')
    pieces = [function(source, kind, name) for kind, name in (
        ('static int', 'key_pump'), ('void', 'automation_reset'), ('void', 'automation_quantum'))]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'check.c'
        path.write_text('\n'.join([PRELUDE, *pieces, CASES]), encoding='utf-8')
        exe = path.with_suffix('.exe')
        subprocess.run([args.cc, '-std=c11', '-Wall', '-Werror', str(path), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
    print('Passed interrupted pump, bounded timeout, ordered resumption, and both reset controls.')


if __name__ == '__main__':
    main()
