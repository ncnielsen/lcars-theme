# LCARS desktop theme for Ubuntu 26.04

A Star Trek–style LCARS theme for the GNOME desktop on Ubuntu 26.04. **Super+R** opens a
full-screen LCARS menu for switching ship conditions, tactical systems and operations.

![The LCARS menu, opened with Super+R](docs/menu.png)

## Install

```bash
git clone <this repo> lcars-theme
cd lcars-theme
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
SHIP CONDITION ▸   Condition Green · Red Alert · Yellow Alert · Warp 9 · Cloak · Ship's Night
TACTICAL ▸         Shields Up/Down · Away Team · Self-Destruct ▸ (Code 0-0-0-destruct-0 · Abort)
OPERATIONS ▸       Captain's Log · Read Captain's Log · Damage Report · Hail · Update Stardate
SETTINGS ▸         Sound Effects ON/OFF
```

Exactly one ship condition is active (marked ●). Selecting the active one again returns to
Condition Green. Leaving a condition restores everything it changed.

| Condition | What it does |
|---|---|
| Green | LCARS deep-space wallpaper, orange accent |
| Red Alert | red wallpaper, klaxon, accent pulses red/orange |
| Yellow Alert | amber wallpaper and accent |
| Warp 9 | warp wallpaper, blue accent, *performance* power profile |
| Cloak | grey wallpaper, screen dimmed to 35 %, sound muted, Do Not Disturb |
| Ship's Night | starfield wallpaper, purple accent, Night Light on, dark style |

**Tactical:** *Shields Up* turns on Do Not Disturb and locks the screen; *Shields Down* turns DND
off. *Away Team* plays the transporter, mutes and suspends; sound returns on wake-up.
*Self-Destruct* starts a 10-second countdown that **powers the computer off**. Abort it from
the same submenu or with `lcars self-destruct abort`.

**Operations:** *Captain's Log* asks for a line of text and appends it with the stardate to
`~/captains-log.md`. *Damage Report* shows disk, battery, memory, failed services and pending
updates. *Hail* sends a notification with a hail whistle.

## Terminal commands

```
lcars                       help
lcars toggle red            any condition: green red yellow warp cloak night
red-alert [on|off]          shortcuts for the two original modes
warp [on|off]
make; hail "Build done"     notify when a long command finishes
lcars log "text"            Captain's Log entry without the dialog
lcars sound off             sound effects off (same as the menu setting)
LCARS_DRYRUN=1 lcars ...    print lock/suspend/poweroff instead of doing them
```

## Sounds

All sounds are synthesized at install time by `share/lcars/make_sounds.py`. To use your own,
put files with the same names (`red-alert`, `warp`, `transporter`, `hail`, `beep-move`, …; formats
`.oga .ogg .wav .flac`) into `~/.local/share/lcars/sounds/custom/`. They take priority.

## What the installer sets up

- `~/.local/bin`: `lcars`, `lcars-menu`, `lcars-stardate`, `red-alert`, `warp`, `hail`
- `~/.local/share/lcars`: wallpaper generators and sounds
- `~/Pictures/Wallpapers/lcars-*.png`: six wallpapers, redrawn hourly with the current stardate
  (`lcars-stardate.timer`)
- Antonio font, Papirus-Dark icons, Adwaita-dark, orange accent, Antonio title bars,
  24-hour clock, no hot corners, battery percentage
- Ubuntu Dock at the bottom, translucent black, intellihide; desktop icons without Home
- Blur my Shell extension (bundled) with its settings
- Ptyxis terminal: LCARS palette, 88 % opacity
- Super+R → `lcars-menu`. Other custom shortcuts are kept; one that used Super+R loses that key.

## Uninstall

`./uninstall.sh` returns to Condition Green, then removes the shortcut, timer, programs and
wallpapers and resets the wallpaper and accent colour.

## Credits and licenses

- Antonio font: The Antonio Project Authors, SIL Open Font License (`share/fonts/antonio/OFL.txt`)
- Blur my Shell: Aurélien Hamy (aunetx), GPL-3.0 (license inside the bundled zip)
- Star Trek and LCARS are trademarks of CBS Studios. This is a personal fan theme; it contains
  no original Star Trek artwork or sound recordings.
