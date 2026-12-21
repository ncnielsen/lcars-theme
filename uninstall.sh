#!/bin/bash
# Removes the LCARS theme's programs, shortcut, timer and wallpapers, and resets the
# appearance settings it changed. Leaves the Antonio font, Papirus icons and Blur my Shell installed.
set -uo pipefail
[[ $EUID -eq 0 ]] && { echo "Run as your normal user, not with sudo."; exit 1; }
read -r -p "Remove the LCARS theme? [y/N] " a; [[ ${a,,} == y* ]] || { echo "Stopped."; exit 1; }

BIN="$HOME/.local/bin"
# stand down all stations first so dimming, mute, Night Light, DND and power profile are restored
[[ -x $BIN/lcars ]] && "$BIN/lcars" sound off >/dev/null && "$BIN/lcars" shields down >/dev/null && "$BIN/lcars" stand-down >/dev/null

python3 - <<'EOF'
import subprocess, ast
S = "org.gnome.settings-daemon.plugins.media-keys"
mine = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/lcars-menu/"
cur = subprocess.run(["gsettings", "get", S, "custom-keybindings"], capture_output=True, text=True).stdout.strip()
paths = [] if cur.startswith("@as") else ast.literal_eval(cur)
if mine in paths:
    paths.remove(mine)
    subprocess.run(["gsettings", "set", S, "custom-keybindings", str(paths)])
subprocess.run(["dconf", "reset", "-f", mine])
EOF

gdbus call --session --dest local.lcars.Menu --object-path /local/lcars/Menu \
  --method org.freedesktop.Application.ActivateAction quit '[]' '{}' >/dev/null 2>&1
rm -f "$HOME/.local/share/dbus-1/services/local.lcars.Menu.service" "$HOME/.config/autostart/lcars-menu.desktop"
systemctl --user disable --now lcars-stardate.timer 2>/dev/null
rm -f "$HOME/.config/systemd/user/lcars-stardate."{service,timer}; systemctl --user daemon-reload
rm -f "$BIN"/{lcars,lcars-menu,lcars-stardate,red-alert,warp,hail}
rm -rf "$HOME/.local/share/lcars" "${XDG_CACHE_HOME:-$HOME/.cache}/lcars" "${XDG_STATE_HOME:-$HOME/.local/state}/lcars" "${XDG_CONFIG_HOME:-$HOME/.config}/lcars"
rm -f "$HOME/Pictures/Wallpapers"/lcars-*.png
for k in picture-uri picture-uri-dark; do gsettings reset org.gnome.desktop.background $k; done
gsettings reset org.gnome.desktop.screensaver picture-uri
gsettings reset org.gnome.desktop.interface accent-color
echo "LCARS theme removed. ~/captains-log.md was kept."
