"""Schedule one authorized test action after the real child record is published."""

from unittest.mock import patch

from deskmate_formats.supervisor import deterministic


def after_child_publication(state, action):
    write = deterministic._write_once

    def publish(path, record):
        write(path, record)
        if path == state / "child.json":
            # The caller owns run() until its finally block finishes. A failed
            # test assertion here still terminates the child before teardown.
            action()

    return patch.object(deterministic, "_write_once", publish)
