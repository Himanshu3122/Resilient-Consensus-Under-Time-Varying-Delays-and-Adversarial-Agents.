"""Allow ``python -m rdc``.

The ``__name__`` guard is required: on Windows and macOS, multiprocessing
re-imports the main module in every worker process.
"""

from rdc.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
