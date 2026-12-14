"""Measure matched RSX Corkboard input on an already launched, owned, held clone.

Run once per fresh guest. After the process exits use draw_disk.extract on the
stopped disk. The socket journal, screen captures and launch receipt are private.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys

from PIL import Image

# A direct script run needs the package, and a checkout may not install it. The
# imported qualification module no longer inserts the checkout source, so this
# standalone caller bootstraps it before that import.
if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))

from accounted_input import AccountingClient  # noqa: E402
from input_delivery_qualification import Session, box, inp, profiles  # noqa: E402


LINES = ('FF INPUT 01', 'ALPHA BRAVO CHARLIE')
# Freebuff burst-02 empty Corkboard title, RGB rows, (278,105)..(363,127).
TITLE_SHA256 = 'f50a853b7f233ff6325511de240d786a19a290559c47f7e947de38f5c71c24fd'


def observe_note(session, name):
    png = session.input.frame()[0]
    title = Image.open(io.BytesIO(png)).convert('RGB').crop((278, 105, 364, 128))
    if hashlib.sha256(title.tobytes()).hexdigest() != TITLE_SHA256:
        session.capture(name + '-unexpected', png)
        raise ValueError('Corkboard title did not match the reference')
    return session.capture(name, png)


def trial(client, out, arm):
    session = Session(client, out)
    start = client.status()
    if start['ms'] != 0 or start['held'] is not True or start['paused'] is not False:
        raise ValueError('trial requires a fresh held guest at zero')
    if not session.boot_to_dos():
        raise ValueError('DOS prompt missing')
    prompt = session.prompt()
    dos = profiles.DosPrompt(session.input, prompt, occurrence='last')
    result = dos.submit('MOUSE')
    if not result.succeeded:
        raise ValueError('driver invocation unconfirmed')
    entry = session.input.type_text('DESK', anchor=prompt, occurrence='last')
    if entry.status != inp.OBSERVED:
        raise ValueError(f'DESK entry unconfirmed: {entry.status}')
    client.tap(0x1c)
    if not session.step_until(lambda: client.status()['bios_mode'] not in inp.TEXT_MODES):
        raise ValueError('graphics mode missing')
    for _ in range(3):
        session.input.await_render(6000, slice_ms=200)
    session.input.press(0x44)
    session.input.press(*([0x150] * 5))
    session.input.press(0x1c)
    for _ in range(2):
        session.input.await_render(4000, slice_ms=200)
    opened = observe_note(session, 'open')
    rows = []
    for index, text in enumerate(LINES):
        before = client.input_state()
        first = client.status()['ms']
        samples = []
        for ch in text:
            client.type_ascii(ch)
            ring = session.input.bios_keyboard_queue()
            if not ring['valid']:
                raise ValueError('invalid BIOS ring observation')
            samples.append(ring['depth'])
            if arm != 'pressure':
                client.step(40)
        drained = session.input.wait_drained(4000)
        if drained['depth'] != 0:
            raise ValueError('BIOS ring did not drain')
        client.step(250)
        rows.append(dict(text=text, requested=sum(4 if ch.isupper() else 2 for ch in text),
                         start_ms=first, end_ms=client.status()['ms'], before=before,
                         after=client.input_state(), depth_after_char=samples, drain=drained))
        if index == 0:
            client.tap(0x1c)
            client.step(120)
    typed = observe_note(session, 'typed')
    client.step(600)
    client.tap(1)
    client.step(900)
    return dict(arm=arm, opened=opened, typed=typed, lines=rows,
                final_ms=client.status()['ms'], capabilities=client.capabilities())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--machine', required=True, type=Path)
    parser.add_argument('--port', required=True, type=int)
    parser.add_argument('--arm', required=True, choices=('production', 'paced', 'pressure'))
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=False)
    cls = box.Client if args.arm == 'production' else AccountingClient
    with cls(args.machine / 'automation.token', port=args.port, timeout=30,
             journal=args.out / 'wire.jsonl') as client:
        caps = client.capabilities()
        if args.arm == 'production' and caps:
            raise ValueError('unexpected capabilities for the pinned production build')
        if args.arm != 'production':
            client.input_state()
        result = trial(client, args.out, args.arm)
        (args.out / 'trial.json').write_text(json.dumps(result, indent=2))
        client.quit()


if __name__ == '__main__':
    main()
