"""Compile the patched queue functions and the cancel branch with synthetic state.

The fixture supplies token arrays directly to the extracted cancel branch. The
keyboard, clock, debugger state, response buffer and completion callbacks are
test doubles. Request tokenization, status/capability dispatch, timed response
serialization, socket delivery, guest consumption and concurrent clients are
outside this harness. Python wire transcripts separately test client decisions.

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
#include <stdio.h>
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
static uint64_t key_seq, key_accepted, frame_count;
static int held = 1;
static struct { size_t len; char buf[256]; } resp;
#define sb_printf(out, ...) snprintf((out)->buf, sizeof((out)->buf), __VA_ARGS__)
static const char *error_reply;
static void respond_error(const char *why) { error_reply = why; }
static void complete(void) { /* Transport completion is outside the fixture. */ }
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
static void check_target_tokens(void)
{
    key_generation = 0;
    key_seq = 0;
    assert(key_target_matches("0", "0"));
    assert(!key_target_matches("00", "0"));
    assert(!key_target_matches("0", "00"));

    key_generation = 2;
    key_seq = 10;
    const char *bad_gen[] = {"02", "+2", "-1", "0x2", " 2", "2 ", "2\t", "", "2x", "1"};
    const char *bad_seq[] = {"010", "+10", "-1", "0xA", " 10", "10 ", "10\t", "1\t0", "1 0", "", "10x", "9"};
    assert(key_target_matches("2", "10"));
    for (size_t i = 0; i < sizeof(bad_gen) / sizeof(*bad_gen); i++)
        assert(!key_target_matches(bad_gen[i], "10"));
    for (size_t i = 0; i < sizeof(bad_seq) / sizeof(*bad_seq); i++)
        assert(!key_target_matches("2", bad_seq[i]));

    key_generation = UINT32_MAX;
    key_seq = UINT64_MAX;
    assert(key_target_matches("4294967295", "18446744073709551615"));
    assert(!key_target_matches("4294967296", "18446744073709551615"));
    assert(!key_target_matches("4294967295", "18446744073709551616"));
}

static void check_nonempty_cancel(void)
{
    key_generation = 2;
    key_seq = 10;
    emu_ms = 0;
    reset_on_call = 0;
    seed(4);
    /* Seed previous history: 20 forwarded and 3 discarded before this request. */
    key_accepted = 27;
    key_forwarded = 20;
    key_dropped = 3;
    automation_quantum();
    gdbstub_step = 0;
    automation_quantum();
    assert(!strcmp(reason, "debugger") && cmd == CMD_NONE);
    assert(key_head == 1 && calls == 1 && observed[0] == 1);
    assert(key_forwarded == 21 && key_count - key_head == 3);

    const char *targets[][2] = {{"1","10"}, {"2","9"}, {"02","10"}, {"2","010"}};
    for (size_t i = 0; i < sizeof(targets) / sizeof(*targets); i++) {
        const char *args[] = {"key", "cancel", targets[i][0], targets[i][1]};
        error_reply = NULL;
        cancel_tokens(4, args);
        assert(error_reply && !strcmp(error_reply, "queue target required or stale"));
        assert(key_head == 1 && key_count == 4 && key_accepted == 27);
        assert(key_forwarded == 21 && key_dropped == 3 && calls == 1);
    }

    const char *args[] = {"key", "cancel", "2", "10"};
    error_reply = NULL;
    cancel_tokens(4, args);
    assert(!error_reply && key_head == key_count && key_count == 4);
    assert(key_accepted == 27 && key_forwarded == 21 && key_dropped == 6);
    assert(key_generation == 2 && key_seq == 10 && calls == 1);
    assert(!strcmp(resp.buf, "{\"ok\":true,\"cancelled\":3,\"seq\":10,\"dropped\":6,"
                             "\"generation\":2,\"ms\":1,\"frames\":0,\"held\":true}"));

    cancel_tokens(4, args);
    assert(!error_reply && key_accepted == 27 && key_forwarded == 21 && key_dropped == 6);
    assert(!strcmp(resp.buf, "{\"ok\":true,\"cancelled\":0,\"seq\":10,\"dropped\":6,"
                             "\"generation\":2,\"ms\":1,\"frames\":0,\"held\":true}"));
    gdbstub_step = GDBSTUB_EXEC;
    cmd = CMD_WAIT_QUEUE;
    cmd_deadline = emu_ms + 20;
    automation_quantum();
    assert(matched == 1 && cmd == CMD_NONE);
    emu_ms += KEY_GAP_MS;
    assert(!key_pump() && calls == 1 && key_head == key_count);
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
    for (int i = 0; i < 20 && cmd != CMD_NONE; i++)
        automation_quantum();
    assert(cmd == CMD_NONE);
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
    check_target_tokens();
    check_nonempty_cancel();
    return 0;
}
'''


def function(source, return_type, name):
    start = source.index(f'\n{return_type}\n{name}(') + 1
    end = source.index('\n}\n', start) + 2
    return source[start:end]


def cancel_branch(source):
    """Lift the patched emulator branch verbatim from its guard through its body."""
    guard = 'if (!strcmp(argv[0], "key") && argc >= 2 && !strcmp(argv[1], "cancel")) {'
    following = ' else if (!strcmp(argv[0], "key") && (argc >= 3)) {'
    start = source.index(guard)
    end = source.index(following, start)
    branch = source[start:end]
    return 'static void cancel_tokens(int argc, const char **argv) {\n' + branch + '\n}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('automation_c', type=Path)
    parser.add_argument('--cc', default='cc')
    args = parser.parse_args()
    source = args.automation_c.read_text(encoding='utf-8')
    pieces = [function(source, kind, name) for kind, name in (
        ('static int', 'key_target_matches'), ('static int', 'key_pump'),
        ('void', 'automation_reset'), ('void', 'automation_quantum'))]
    pieces.append(cancel_branch(source))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'check.c'
        path.write_text('\n'.join([PRELUDE, *pieces, CASES]), encoding='utf-8')
        exe = path.with_suffix('.exe')
        subprocess.run([args.cc, '-std=c11', '-Wall', '-Werror', str(path), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
    print('Passed interrupted pump, bounded timeout, ordered resumption, both reset controls, canonical targets, and nonempty cancellation.')


if __name__ == '__main__':
    main()
