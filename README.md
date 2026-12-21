<img src="docs/logo.png" alt="LCARS logo" width="160" align="right">

# LCARS desktop theme for Ubuntu 26.04

A Star Trek–style LCARS theme for the GNOME desktop on Ubuntu 26.04. **Super+R** opens a
full-screen LCARS menu laid out like the bridge stations: Command, Helm, Tactical and Operations.

![The LCARS menu, opened with Super+R](docs/menu.png)

## Install

With git:

```bash
git clone https://github.com/ncnielsen/lcars-theme.git
cd lcars-theme
./install.sh
```

Or from the zip (from gnome-look.org, or *Code → Download ZIP* / a release on GitHub):

```bash
cd ~/Downloads
unzip lcars-theme-1.2.zip      # or right-click the zip in Files → Extract
cd lcars-theme                 # GitHub zips unpack as lcars-theme-main or lcars-theme-1.2
./install.sh
```

Run it as your normal user from a terminal in your logged-in GNOME session. It asks for
`sudo` only if packages are missing. Log out and back in once afterwards.

The installer checks `/etc/os-release` first. On anything other than Ubuntu 26.04, or outside
a GNOME session, it warns you and asks whether to **continue** or **stop**. Stopping changes
nothing. Use `./install.sh --force` to continue without asking.

Running the installer again is safe: it updates the theme in place.

## The menu (Super+R)

| Key | Action |
|---|---|
| ↑ / ↓ | select |
| → | open submenu |
| ← | back up a level |
| Enter | execute (also opens submenus) |
| Esc, Super+R, or clicking elsewhere | close |

```
COMMAND ▸      Condition Green · Yellow Alert · Red Alert · Captain's Log · Read Captain's Log
               · Self-Destruct ▸ (Code 0-0-0-destruct-0 · Abort) · All Stations Stand Down
HELM ▸         All Stop · Full Impulse · Warp 9
TACTICAL ▸     Shields Up/Down · Cloak
OPERATIONS ▸   Hail · Away Team · Damage Report · Ship's Night · Update Stardate
COMPUTER ▸     Sound Effects ON/OFF · LCARS Messages ON/OFF
```

Each station keeps its own state, and states combine: you can be at Red Alert and Warp 9 with
shields up. Active states are marked ●; selecting an active one again returns that station to
normal. Turning a state off restores everything it changed. *All Stations Stand Down* returns
everything except the shields to normal.

| Station | State | What it does |
|---|---|---|
| Command | Condition Green | no alert (normal) |
| | Yellow Alert | amber wallpaper and accent |
| | Red Alert | red wallpaper, klaxon, accent pulses red/orange |
| Helm | All Stop | *power-saver* power profile |
| | Full Impulse | your own power profile (normal) |
| | Warp 9 | *performance* power profile, warp wallpaper, blue accent |
| Tactical | Shields Up | Do Not Disturb on; *Shields Down* turns it off |
| | Cloak | grey wallpaper, screen dimmed to 35 %, sound muted, Do Not Disturb |
| Operations | Ship's Night | starfield wallpaper, purple accent, Night Light on, dark style |

The desktop can only show one wallpaper and accent colour at a time, so the most important
active state decides them: Red Alert, then Yellow Alert, Cloak, Warp 9, Ship's Night, and
otherwise the green LCARS deep-space look.

| Normal (deep space) | Red Alert |
|---|---|
| ![Normal LCARS wallpaper](docs/wall-deep-space.jpg) | ![Red Alert wallpaper](docs/wall-red-alert.jpg) |
| **Warp 9** | **Menu: Command station** |
| ![Warp 9 wallpaper](docs/wall-warp.jpg) | ![The Command submenu](docs/menu-command.png) |

**Command:** *Captain's Log* asks for a line of text and appends it with the stardate to
`~/captains-log.md`. *Self-Destruct* starts a 10-second countdown that **powers the computer off**.
Abort it from the same submenu or with `lcars self-destruct abort`.

**Operations:** *Hail* sends a notification with a hail whistle. *Away Team* plays the
transporter, mutes and suspends without locking the screen; sound returns on wake-up. *Damage Report* shows disk, battery,
memory, failed services and pending updates.

## Terminal commands

```
lcars                       help
lcars alert red             alert status: green yellow red
lcars helm warp             helm: stop impulse warp
lcars cloak on              also off/toggle; same for lcars night and lcars shields up/down
lcars stand-down            everything except shields back to normal
lcars toggle NAME           switch NAME on, or back to normal if it is on
red-alert [on|off]          shortcuts (warp off = full impulse)
warp [on|off]
make; hail "Build done"     notify when a long command finishes
lcars log "text"            Captain's Log entry without the dialog
lcars sound off             sound effects off (same as the menu setting)
lcars messages off          status notifications off (same as the menu setting)
LCARS_DRYRUN=1 lcars ...    print suspend/poweroff instead of doing them
```

## Sounds

All sounds are synthesized at install time by `share/lcars/make_sounds.py`. To use your own,
put files with the same names (`red-alert`, `warp`, `impulse`, `all-stop`, `decloak`, `transporter`, `hail`, `beep-move`, …; formats
`.oga .ogg .wav .flac`) into `~/.local/share/lcars/sounds/custom/`. They take priority.

## What the installer sets up

- `~/.local/bin`: `lcars`, `lcars-menu`, `lcars-stardate`, `red-alert`, `warp`, `hail`
- `~/.local/share/lcars`: the menu, wallpaper generators and sounds
- `~/Pictures/Wallpapers/lcars-*.png`: six wallpapers at your screen size, redrawn hourly with the
  current stardate (`lcars-stardate.timer`). The starfield behind the text is drawn once and kept
  in `~/.cache/lcars`, so the hourly update takes a few seconds.
- Antonio font, Papirus-Dark icons, Adwaita-dark, orange accent, Antonio title bars,
  24-hour clock, no hot corners, battery percentage
- Ubuntu Dock at the bottom, translucent black, intellihide; desktop icons without Home
- Blur my Shell extension (bundled) with its settings
- Ptyxis terminal: LCARS palette, 88 % opacity
- Super+R → `lcars-menu`. Other custom shortcuts are kept; one that used Super+R loses that key.
  The menu stays running in the background (about 60 MB of memory) so it opens at once; it starts
  with your session (`~/.config/autostart/lcars-menu.desktop`) or on the first Super+R
  (`~/.local/share/dbus-1/services/local.lcars.Menu.service`).

## Uninstall

`./uninstall.sh` stands down all stations (shields too), then removes the shortcut, timer, programs and
wallpapers and resets the wallpaper and accent colour.

## Credits and licenses

The theme itself (scripts, wallpaper and sound generators) is released under the MIT License,
see `LICENSE`. The bundled third-party parts keep their own licenses:

- [Blur my Shell](https://github.com/aunetx/blur-my-shell) by Aurélien Hamy (aunetx), version 80,
  bundled as `share/extensions/blur-my-shell@aunetx.zip` and installed by `install.sh`.
  GPL-3.0; the full license text is the `LICENSE` file inside the zip. Only the settings in
  `share/dconf/blur-my-shell.ini` are part of this theme. If you like it, consider
  [supporting the author](https://ko-fi.com/aunetx).
- Antonio font: The Antonio Project Authors, SIL Open Font License (`share/fonts/antonio/OFL.txt`)
- Star Trek and LCARS are trademarks of CBS Studios. This is a personal fan theme; it contains
  no original Star Trek artwork or sound recordings.
