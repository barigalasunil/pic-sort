"""Allow `python -m picsort` (handy when picsort.exe is blocked by policy)."""

from picsort.cli import main

if __name__ == "__main__":
    main()
