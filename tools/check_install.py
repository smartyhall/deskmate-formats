"""Run against the installed wheel, with no src path injection."""
import importlib.metadata
from importlib.resources import files
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import sysconfig

import deskmate_formats.calendar.personal as personal
from deskmate_formats.calendar.writer import Appointment, capacity
from deskmate_formats.observer.http import ObserverServer
from deskmate_formats.supervisor.protocol import PROFILE_SHA256

assert personal.FILE_SIZE == 6144 and Appointment and callable(capacity)
assert callable(ObserverServer)
assert "PIL" not in sys.modules
assets = files("deskmate_formats.observer")
for name in ("dashboard.css", "dashboard.js"):
    assert assets.joinpath(name).read_bytes()
    assert assets.joinpath(name + ".license").read_bytes()
supervisor = files("deskmate_formats.supervisor")
for name in ("codex-0.166.0.json", "CODEX-NOTICE.txt"):
    assert supervisor.joinpath(name + ".license").read_bytes()
assert sha256(supervisor.joinpath("codex-0.166.0.json").read_bytes()).hexdigest() == PROFILE_SHA256

dist = importlib.metadata.distribution("deskmate-formats")
assert dist.version == "0.1.0.dev0"
for command in (
    "deskmate-preserve",
    "deskmate-font",
    "deskmate-sound",
    "deskmate-music",
    "deskmate-calendar",
    "deskmate-calendar-append",
    "deskmate-86box-mcp",
    "deskmate-86box-observer",
    "deskmate-observer-event",
    "deskmate-observer-codex",
    "deskmate-supervisor-task",
    "deskmate-supervisor-s0",
    "deskmate-supervisor-s2",
    "deskmate-supervisor-s3",
    "deskmate-supervisor-deterministic",
    "deskmate-supervisor-campaigns",
    "deskmate-observer-campaigns",
    "deskmate-observer-snapshot",
    "deskmate-test-perf",
    "deskmate-lab",
):
    matches = [entry for entry in dist.entry_points if entry.name == command]
    assert len(matches) == 1 and callable(matches[0].load())
    executable = Path(sysconfig.get_path("scripts")) / (
        command + (".exe" if sys.platform == "win32" else "")
    )
    subprocess.run([str(executable), "--help"], check=True, stdout=subprocess.DEVNULL)
    if command == "deskmate-supervisor-task":
        sample = (b'{"schema_version":1,"id":"sample","revision":1,"idempotency_key":"sample-1",'
                  b'"title":"Check install","description":"Synthetic task","category":"verification",'
                  b'"profile":"offline","resources":["source-read"],"dependencies":[]}')
        subprocess.run([str(executable), "validate"], input=sample, check=True, stdout=subprocess.DEVNULL)
# The installed launcher must resolve to a packaged file, not a repository path:
# importing the package or printing --help does not show that a wheel can start
# anything, because tools/86box_launch.py does not exist in site-packages.
from deskmate_formats.lab import launch as lab_launch

described = lab_launch.launcher()
launcher_file = Path(described["file"])
assert described["module"] == "deskmate_formats.lab.launcher"
assert launcher_file.is_file(), launcher_file
assert sha256(launcher_file.read_bytes()).hexdigest() == described["sha256"]
assert launcher_file.is_relative_to(Path(dist.locate_file("deskmate_formats"))), launcher_file
installed_lab = Path(sysconfig.get_path("scripts")) / (
    "deskmate-lab" + (".exe" if sys.platform == "win32" else ""))
resolved = json.loads(subprocess.run([str(installed_lab), "launcher"], check=True,
                                     capture_output=True, text=True).stdout)
assert Path(resolved["file"]).is_file()
assert resolved["sha256"] == described["sha256"]
print("Installed package, observer assets, all CLI entry points and the installed "
      "launcher resolution passed", sys.version.split()[0])
