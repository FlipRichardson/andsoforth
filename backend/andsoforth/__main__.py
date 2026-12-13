"""Entry point for `python -m andsoforth`; see cli.py for the commands."""
import sys

from .cli import main

sys.exit(main())
