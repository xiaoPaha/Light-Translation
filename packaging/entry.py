"""PyInstaller entry script (keeps package-relative imports working)."""

from __future__ import annotations

import sys

from lighttranslation.app import main

if __name__ == "__main__":
    sys.exit(main())
