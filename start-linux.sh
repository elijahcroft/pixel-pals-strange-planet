#!/bin/sh
cd "$(dirname "$0")" || exit 1
if python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
  python3 server.py --open
else
  echo
  echo "  You need Python 3.9 or newer, which is free."
  echo "  Get it from https://www.python.org/downloads/ and install it, then start this again."
fi
echo
printf "Press Return to close. "
read -r _
