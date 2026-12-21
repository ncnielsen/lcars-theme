#!/bin/bash
# LCARS desktop theme installer for Ubuntu 26.04 (GNOME).
# Usage: ./install.sh [--force]     --force: continue on an untested Ubuntu version without asking
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_ID=ubuntu
TARGET_VERSION=26.04
FORCE=0
[[ ${1:-} == --force ]] && FORCE=1

B=$'\e[1m'; O=$'\e[38;5;214m'; R=$'\e[38;5;203m'; G=$'\e[38;5;114m'; N=$'\e[0m'
step() { echo "${O}${B}▌${N} $*"; }
ok()   { echo "  ${G}✓${N} $*"; }
warn() { echo "${R}${B}WARNING:${N} $*"; }
die()  { echo "${R}${B}ERROR:${N} $*" >&2; exit 1; }

ask_continue() { # ask_continue PROMPT — returns only if the user chose to continue
  if (( FORCE )); then echo "  --force given: continuing."; return; fi
  if [[ ! -t 0 ]]; then die "No terminal to ask on. Re-run with --force to continue anyway."; fi
  local a
  while true; do
    read -r -p "$1 [c]ontinue / [s]top: " a
    case ${a,,} in
      c|continue|y|yes) return ;;
      s|stop|n|no|"")   echo "Stopped. Nothing was changed."; exit 1 ;;
    esac
  done
}

echo
echo "${O}${B}  ╭──────────────────────────────────────────╮${N}"
echo "${O}${B}  │  LCARS DESKTOP THEME · INSTALLER         │${N}"
echo "${O}${B}  ╰──────────────────────────────────────────╯${N}"
echo

# ---------------------------------------------------------------- preflight
[[ $EUID -eq 0 ]] && die "Run this as your normal user, not with sudo. It asks for sudo itself when needed."

step "Checking the operating system"
OS_ID=unknown; OS_VERSION=unknown; OS_NAME=unknown
OS_RELEASE=${LCARS_OS_RELEASE:-/etc/os-release}   # override only for testing the version check
if [[ -r $OS_RELEASE ]]; then
  # shellcheck disable=SC1090
  . "$OS_RELEASE"
  OS_ID=${ID:-unknown}; OS_VERSION=${VERSION_ID:-unknown}; OS_NAME=${PRETTY_NAME:-$OS_ID $OS_VERSION}
fi
if [[ $OS_ID == "$TARGET_ID" && $OS_VERSION == "$TARGET_VERSION" ]]; then
  ok "$OS_NAME"
else
  echo
  warn "This theme was built and tested on Ubuntu $TARGET_VERSION."
  echo "         This system is: $OS_NAME"
  echo "         Package names, GNOME settings and the bundled Blur my Shell extension may not"
  echo "         match this version, so parts of the theme can fail or look different."
  echo
  ask_continue "Install anyway?"
fi

if [[ ${XDG_CURRENT_DESKTOP:-} != *GNOME* ]]; then
  echo
  warn "This theme needs a GNOME desktop session (found: '${XDG_CURRENT_DESKTOP:-none}')."
  echo "         Run the installer from a terminal inside your logged-in GNOME desktop."
  echo
  ask_continue "Install anyway?"
fi
ok "Desktop: ${XDG_CURRENT_DESKTOP:-unknown} (${XDG_SESSION_TYPE:-unknown})"

# ---------------------------------------------------------------- packages
step "Checking required packages"
PKGS=(python3 python3-gi gir1.2-gtk-4.0 gir1.2-rsvg-2.0 libnotify-bin zenity pipewire-bin wireplumber
      power-profiles-daemon update-notifier-common papirus-icon-theme ptyxis gnome-shell-ubuntu-extensions
      unzip fontconfig dconf-cli)
MISSING=()
for p in "${PKGS[@]}"; do dpkg -s "$p" >/dev/null 2>&1 || MISSING+=("$p"); done
if (( ${#MISSING[@]} )); then
  echo "  Installing: ${MISSING[*]}"
  sudo apt-get update -qq
  sudo apt-get install -y "${MISSING[@]}"
fi
ok "All packages present"

# ---------------------------------------------------------------- files
BIN="$HOME/.local/bin"; SHARE="$HOME/.local/share"; L="$SHARE/lcars"
step "Installing programs and generators"
mkdir -p "$BIN" "$L" "$HOME/Pictures/Wallpapers"
install -m 755 "$REPO"/bin/* "$BIN/"
install -m 644 "$REPO"/share/lcars/*.py "$L/"
ok "Commands in $BIN: $(cd "$REPO/bin" && echo *)"

step "Generating sound effects"
python3 -I "$L/make_sounds.py" "$L/sounds" | sed 's/^/  /'

step "Installing the Antonio font (SIL Open Font License)"
mkdir -p "$SHARE/fonts/antonio"
install -m 644 "$REPO"/share/fonts/antonio/* "$SHARE/fonts/antonio/"
fc-cache -f "$SHARE/fonts" >/dev/null
ok "Antonio installed"

step "Rendering LCARS wallpapers (takes a few seconds)"
"$BIN/lcars-stardate" | sed 's/^/  /'
ok "$(ls "$HOME/Pictures/Wallpapers"/lcars-*.png | wc -l) wallpapers in ~/Pictures/Wallpapers"

step "Installing the hourly stardate timer"
mkdir -p "$HOME/.config/systemd/user"
install -m 644 "$REPO"/share/systemd/lcars-stardate.{service,timer} "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable --now lcars-stardate.timer >/dev/null 2>&1 && ok "lcars-stardate.timer enabled" \
  || warn "Could not enable the timer (no user systemd session?). Wallpapers will not update their stardate."

step "Installing the Ptyxis terminal palette"
mkdir -p "$SHARE/org.gnome.Ptyxis/palettes"
install -m 644 "$REPO/share/ptyxis/lcars.palette" "$SHARE/org.gnome.Ptyxis/palettes/"
PROFILE=$(gsettings get org.gnome.Ptyxis default-profile-uuid 2>/dev/null | tr -d "'" || true)
if [[ -z $PROFILE ]]; then
  PROFILE=$(python3 -c "import uuid; print(uuid.uuid4().hex)")
  dconf write /org/gnome/Ptyxis/profile-uuids "['$PROFILE']"
  dconf write /org/gnome/Ptyxis/default-profile-uuid "'$PROFILE'"
fi
dconf write "/org/gnome/Ptyxis/Profiles/$PROFILE/palette" "'lcars'"
dconf write "/org/gnome/Ptyxis/Profiles/$PROFILE/opacity" "0.88"
dconf write /org/gnome/Ptyxis/interface-style "'dark'"
ok "Default terminal profile uses the LCARS palette"

# ---------------------------------------------------------------- GNOME settings
step "Applying GNOME appearance settings"
gs() { gsettings set "$@"; }
gs org.gnome.desktop.interface color-scheme prefer-dark
gs org.gnome.desktop.interface gtk-theme Adwaita-dark
gs org.gnome.desktop.interface icon-theme Papirus-Dark
gs org.gnome.desktop.interface cursor-theme Adwaita
gs org.gnome.desktop.interface accent-color orange
gs org.gnome.desktop.interface enable-hot-corners false
gs org.gnome.desktop.interface show-battery-percentage true
gs org.gnome.desktop.interface clock-format 24h
gs org.gnome.desktop.wm.preferences button-layout 'appmenu:minimize,maximize,close'
gs org.gnome.desktop.wm.preferences titlebar-font 'Antonio SemiBold 12'
gs org.gnome.desktop.background picture-options zoom
dconf write /org/gnome/shell/extensions/ding/show-home false
dconf load /org/gnome/shell/extensions/dash-to-dock/ < "$REPO/share/dconf/dash-to-dock.ini"
ok "Dark style, Papirus icons, orange accent, Antonio title bars, dock"

step "Installing the Blur my Shell extension (GPL-3, bundled)"
gnome-extensions install --force "$REPO/share/extensions/blur-my-shell@aunetx.zip"
dconf load /org/gnome/shell/extensions/blur-my-shell/ < "$REPO/share/dconf/blur-my-shell.ini"
python3 - <<'EOF'
import subprocess, ast
def get(k):
    v = subprocess.run(["gsettings", "get", "org.gnome.shell", k], capture_output=True, text=True).stdout.strip()
    return [] if v.startswith("@as") or not v else ast.literal_eval(v)
want = ["ding@rastersoft.com", "ubuntu-dock@ubuntu.com", "tiling-assistant@ubuntu.com", "blur-my-shell@aunetx"]
enabled = get("enabled-extensions")
enabled += [e for e in want if e not in enabled]
disabled = [e for e in get("disabled-extensions") if e not in want]
subprocess.run(["gsettings", "set", "org.gnome.shell", "enabled-extensions", str(enabled)], check=True)
subprocess.run(["gsettings", "set", "org.gnome.shell", "disabled-extensions", str(disabled)], check=True)
subprocess.run(["gsettings", "set", "org.gnome.shell", "disable-user-extensions", "false"], check=True)
EOF
ok "Blur my Shell installed and enabled (active after the next login)"

# ---------------------------------------------------------------- Super+R
step "Binding Super+R to the LCARS menu"
python3 - "$BIN/lcars-menu" <<'EOF'
import subprocess, sys, ast
S = "org.gnome.settings-daemon.plugins.media-keys"
BASE = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/"
cur = subprocess.run(["gsettings", "get", S, "custom-keybindings"], capture_output=True, text=True).stdout.strip()
paths = [] if cur.startswith("@as") else ast.literal_eval(cur)
# Free Super+R from any other custom shortcut, and drop the old single-purpose shortcuts.
for p in list(paths):
    b = subprocess.run(["gsettings", "get", f"{S}.custom-keybinding:{p}", "binding"], capture_output=True, text=True).stdout.strip()
    if p.endswith(("/red-alert/", "/warp/")):          # older versions of this theme
        paths.remove(p)
        subprocess.run(["dconf", "reset", "-f", p])
    elif b.strip("'").lower() == "<super>r" and not p.endswith("/lcars-menu/"):
        n = subprocess.run(["gsettings", "get", f"{S}.custom-keybinding:{p}", "name"], capture_output=True, text=True).stdout.strip()
        subprocess.run(["gsettings", "set", f"{S}.custom-keybinding:{p}", "binding", ""])
        print(f"  note: removed Super+R from your shortcut {n} (it is now unbound)")
mine = BASE + "lcars-menu/"
if mine not in paths:
    paths.append(mine)
for k, v in (("name", "LCARS menu"), ("command", sys.argv[1]), ("binding", "<Super>r")):
    subprocess.run(["gsettings", "set", f"{S}.custom-keybinding:{mine}", k, v], check=True)
subprocess.run(["gsettings", "set", S, "custom-keybindings", str(paths)], check=True)
EOF
ok "Super+R → lcars-menu"

# The menu keeps running in the background so Super+R opens it at once. D-Bus starts it on
# the first press if needed, and it starts with the session so even that press is quick.
MENU_EXEC="/usr/bin/python3 -I $L/lcars_menu.py --gapplication-service"
mkdir -p "$SHARE/dbus-1/services" "$HOME/.config/autostart"
printf '[D-BUS Service]\nName=local.lcars.Menu\nExec=%s\n' "$MENU_EXEC" > "$SHARE/dbus-1/services/local.lcars.Menu.service"
printf '[Desktop Entry]\nType=Application\nName=LCARS menu\nExec=%s\nNoDisplay=true\nX-GNOME-Autostart-enabled=true\n' \
  "$MENU_EXEC" > "$HOME/.config/autostart/lcars-menu.desktop"
gdbus call --session --dest org.freedesktop.DBus --object-path /org/freedesktop/DBus \
  --method org.freedesktop.DBus.ReloadConfig >/dev/null 2>&1 || true
# stop a menu that is still running from an earlier install, so the next Super+R gets this version
gdbus call --session --dest local.lcars.Menu --object-path /local/lcars/Menu \
  --method org.freedesktop.Application.ActivateAction quit '[]' '{}' >/dev/null 2>&1 || true
pkill -f "$L/lcars_menu.py" 2>/dev/null || true
ok "Menu service installed (runs in the background, about 60 MB of memory)"

step "Standing down all stations (condition green)"
"$BIN/lcars" stand-down >/dev/null
[[ -f "${XDG_CONFIG_HOME:-$HOME/.config}/lcars/sound" ]] || "$BIN/lcars" sound on >/dev/null
ok "Condition green"

echo
echo "${G}${B}Installation complete.${N}"
echo "  • Press ${B}Super+R${N} for the LCARS menu (arrow keys, Enter, Esc)."
echo "  • From a terminal: ${B}lcars${N} (help), ${B}red-alert${N}, ${B}warp${N}, ${B}hail${N}."
echo "  • Log out and back in once so the font, icons and Blur my Shell take full effect."
[[ :$PATH: == *":$BIN:"* ]] || echo "  • $BIN is not on your PATH yet; it will be after you log in again."
echo
