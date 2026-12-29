# Ashen Banners

A single-player medieval grimdark fantasy strategy game: a turn-based campaign on a 3D map, with real-time battles
and sieges between regiments. Six playable factions. Made with Godot 4.7 in GDScript, without addons; the men's
movement, thinking and poses in battle are in Rust (`rust/`), so battles of 2000 men and more run smoothly. The built
library is included in `bin/`: to play you do not need Rust.

There is no installer. You need two things: the free Godot engine (one file, nothing to install) and this folder.

## What you need

- A 64-bit computer with an Intel or AMD processor (not ARM) and Linux or Windows 10 or newer, a mouse and a keyboard.
- On Linux a system from 2022 or newer, such as Ubuntu 22.04 or Linux Mint 21 (glibc 2.34 or newer).
- A graphics chip with OpenGL 3.3. Graphics built into the processor will do: the game then starts with the quality Low.
- About 1.5 GB of free disk space.
- **Godot 4.7.2, the standard build** (not ".NET"). Older versions such as 4.6 do not work.

The game is played and tested on Linux. The Windows version of Godot runs it too, but so far that was only tried under
Wine, not on a real Windows computer.

## Linux

1. **Get Godot.** Download `Godot_v4.7.2-stable_linux.x86_64.zip` from the
   [Godot 4.7.2 page](https://godotengine.org/download/archive/4.7.2-stable/), then make it available as `godot`:

   ```sh
   cd ~/Downloads
   unzip Godot_v4.7.2-stable_linux.x86_64.zip
   mkdir -p ~/.local/bin
   mv Godot_v4.7.2-stable_linux.x86_64 ~/.local/bin/godot
   chmod +x ~/.local/bin/godot
   godot --version
   ```

   The last line should print `4.7.2.stable...`. If it says "command not found", log out and in again, or add
   `~/.local/bin` to your `PATH`.

2. **Get the game:**

   ```sh
   git clone https://github.com/59man/ashen-banners.git
   cd ashen-banners
   ```

   Without git: [download the ZIP](https://github.com/59man/ashen-banners/archive/refs/heads/main.zip), unpack it and
   open a terminal in the folder `ashen-banners-main`.

3. **Play:**

   ```sh
   tools/play.sh
   ```

   The first start prepares the pictures, models and sounds. That takes a minute or more, and no window shows until it
   is done. Later starts are quick.

## Windows

1. **Get Godot.** Download `Godot_v4.7.2-stable_win64.exe.zip` from the
   [Godot 4.7.2 page](https://godotengine.org/download/archive/4.7.2-stable/). Right-click it, choose *Extract All*, and
   put the files in a folder you will find again, for example `C:\Godot`.

2. **Get the game.** [Download the ZIP](https://github.com/59man/ashen-banners/archive/refs/heads/main.zip),
   right-click it and choose *Extract All*, for example to `C:\Games`. Do not start the game from inside the ZIP.

3. **Add the game to Godot (once).**
   - Start `Godot_v4.7.2-stable_win64.exe`. If Windows shows a blue warning, choose *More info*, then *Run anyway*.
   - Click *Import*, go to the folder `ashen-banners-main`, choose the file `project.godot` and confirm.
   - The Godot editor opens and prepares the pictures, models and sounds. Wait until the progress bar is gone; the first
     time this takes a minute or more.

4. **Play.** Press F5 in the editor. From then on you can start Godot, click *Ashen Banners* in the list and choose
   *Run*, without opening the editor.

The same from PowerShell, in the folder of the game:

```powershell
C:\Godot\Godot_v4.7.2-stable_win64_console.exe --headless --path . --import
C:\Godot\Godot_v4.7.2-stable_win64_console.exe --path .
```

## First steps

- The main menu starts a new campaign, continues or loads one, or opens a quick battle, where you pick both armies.
- New here? Begin with *Lessons* in the main menu.
- In a battle, Esc shows every control. Mouse and keyboard follow Total War and Bannerlord.
- If it runs slowly, choose a lower *Quality* in *Options*.

## Updating

With git, run `git pull` in the folder of the game. Without git, download the ZIP again and unpack it over the old folder.
Then start as before: on Linux `tools/play.sh`; on Windows open the project once in the Godot editor, so that new files
are prepared.

Your saved games are not in this folder, so an update does not touch them:

- Linux: `~/.local/share/godot/app_userdata/Ashen Banners`
- Windows: `%APPDATA%\Godot\app_userdata\Ashen Banners`

## If something goes wrong

| What you see | What to do |
|---|---|
| "Failed loading resource", missing pictures or models | The files are not prepared yet: run `godot --headless --path . --import`, or open the project once in the Godot editor |
| `godot: command not found` | Godot is not on your `PATH`: see step 1 for Linux |
| `tools/play.sh: Permission denied` | `chmod +x tools/play.sh` |
| "GDExtension dynamic library not found", "Error loading extension" or "NavGrid not declared" | The Rust library does not load. Check that `bin/` holds `libashen.so` (Linux) or `ashen.dll` (Windows); if not, get the game again. On Linux the system may be too old: see "What you need" |
| Other parse errors at the start | Check `godot --version`: it must be 4.7 or newer |

## For developers

Start a battle at once:

```sh
godot --path . -- --preset=siege --seed=1
```

Presets: `skirmish`, `last_stand`, `mirror`, `field`, `siege`, `defence`, `crossing`, `roster`, `starters`.

`tools/selfcheck.sh` runs the parse check, the unit tests, scripted battles and scripted campaigns, all without a window
(Linux, about 10 minutes, up to 12 GB of memory).

The Rust part is in `rust/`. After a change there, `tools/build_rust.sh` builds the libraries for Linux and Windows into
`bin/` (about a minute). It needs [rustup](https://rustup.rs) with the target `x86_64-pc-windows-gnu`, and `mingw-w64-gcc`;
`tools/build_rust.sh linux` builds only the Linux one and needs just rustup. Before a commit build both and commit `bin/`
with the change: the self-check fails if the libraries do not belong to the source.
