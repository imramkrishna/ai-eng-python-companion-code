"""Allow `python -m pulse ...` as an alias for the `pulse` command."""

import sys

from pulse.cli import main

sys.exit(main())
