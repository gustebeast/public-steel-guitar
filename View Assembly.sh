#!/bin/sh
# Double-click to open this project's last-built model in the web viewer.
cd "$(dirname "$0")" && exec "${PYTHON:-python3.12}" -m cadkit.web.view
