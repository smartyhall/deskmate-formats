"""Compatibility entry point for the 86Box launcher.

The qualified implementation now lives in :mod:`deskmate_formats.lab.launcher` so
that an installed wheel can invoke it by module name; a copy inside ``tools/`` is
not present in site-packages, which is why resolving the launcher by repository
path silently failed for an installed ``deskmate-lab``. This script keeps the
documented command line and every import working from a checkout.

Usage is unchanged::

    python tools/86box_launch.py --machine <clone> [--lab-...]

All guest control remains in the automation client. No GUI clicks, host key
injection, cross-session launch, token printing or emulator modifications are
performed.
"""
from pathlib import Path
import sys

# Imported as a module this file must not change sys.path: an import-time
# insertion of the checkout source would make the origin of deskmate_formats
# depend on import order. A direct script run still resolves the checkout.
_SOURCE = Path(__file__).resolve().parents[1] / 'src'
if __name__ == '__main__' and _SOURCE.is_dir() and str(_SOURCE) not in sys.path:
    sys.path.insert(0, str(_SOURCE))

from deskmate_formats.lab.launcher import *  # noqa: E402,F401,F403
from deskmate_formats.lab.launcher import main  # noqa: E402

if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'86Box launch: {exc}', file=sys.stderr)
        raise SystemExit(2)
