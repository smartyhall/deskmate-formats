"""Backward-compatible checkout CLI; the reusable client is now packaged."""
from pathlib import Path
import sys

# Imported as a module this file must not change sys.path. A portable test loads
# it by path, and an import-time insertion of ``<checkout>/src`` would make the
# origin of ``deskmate_formats`` depend on which module imported it first. A
# direct script run still resolves the checkout source.
if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from deskmate_formats.automation.client import *  # noqa: E402,F403
from deskmate_formats.automation.client import main  # noqa: E402

if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, CommandError) as exc:
        print(f'86Box client: {exc}', file=sys.stderr)
        raise SystemExit(2)
