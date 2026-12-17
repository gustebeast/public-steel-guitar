#!/usr/bin/env bash
# Requires Python 3.12 with cadquery installed:
#   python3.12 -m pip install cadquery
set -e
python3.12 -m src.build "$@"
