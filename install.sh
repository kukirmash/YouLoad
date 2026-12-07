#!/bin/sh
set -eu

cd "$(dirname "$0")"
data_dir=${XDG_DATA_HOME:-"$HOME/.local/share"}
icon_dir="$data_dir/icons/hicolor"

install -Dm755 youload.py "$HOME/.local/bin/youload"
install -Dm644 youload.svg "$icon_dir/scalable/apps/youload.svg"
install -Dm644 io.github.youload.YouLoad.desktop "$data_dir/applications/io.github.youload.YouLoad.desktop"
gtk4-update-icon-cache -f -t "$icon_dir"

echo 'YouLoad установлен.'
