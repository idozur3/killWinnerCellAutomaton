# Kill the Winner – Cellular Automaton

This project implements an interactive **Kill the Winner** cellular automaton simulation with a graphical interface, live population graph, CSV logging, and Matplotlib-based plotting tools.

The application simulates two bacterial strains:

- **Strain A** – fast-growing strain, shown in red.
- **Strain B** – slow-growing immune strain, shown in blue.
- **Inhibited cells** – Strain A cells whose virus has awakened and will die in the next generation.
- **Empty cells** – available grid spaces.

The main interactive program is launched from `main.py`.

---

## Interactive Parameters

All parameters can be adjusted live from the control panel on the right of the window:

- **P_A** – reproduction probability of Strain A (fast grower).
- **P_B** – reproduction probability of Strain B (slow grower).
- **K** – virus-awakening threshold: a Strain A cell surrounded by at least `K` Strain-A neighbours becomes *Inhibited*. `K = 9` disables the virus (the maximum number of Moore neighbours is 8); `K = 0` awakens the virus unconditionally.

### Crowding mortality (extension — anti-freeze rule)

A **density-dependent, per-strain** death mechanism, independent of the virus. It models intraspecific competition/starvation and, crucially, keeps reopening empty cells so the automaton **cannot freeze** into a static configuration. It is controlled by two rows of sliders:

- **N – crowding threshold** (`0`–`8`): a cell becomes eligible to die only once it has at least `N` **same-type** neighbours. `N = 0` means "always eligible" (density-independent, active throughout the whole run).
- **P – death probability** (`0`–`1`): if eligible (crowded), the cell dies with probability `P` this generation. `P = 0` disables mortality for that strain.

Each row has its own **LINK / SPLIT** toggle:

- **LINK** (default): a single slider sets the value for **both** strains at once (Strain A and Strain B kept equal).
- **SPLIT**: the row expands into **two** sliders — red for Strain A (left), blue for Strain B (right) — so each strain can have its own threshold / probability.

With both probabilities at `0`, this extension is inert and the model reproduces the **exact assignment specification** (the only death mechanism is then the scheduled *Inhibited → Empty*).

Keyboard shortcuts: `SPACE` pause · `R` reset · `F` record · `F11` fullscreen · `+ / -` speed.

---

## Project Files

After cloning or extracting the project, the folder should contain these files:

```text
project-folder/
│
├── main.py              # Entry point for the application
├── gui.py               # Pygame graphical interface
├── simulation.py        # Cellular automaton logic
├── plotter.py           # Matplotlib plotting utilities
├── config.py            # Shared constants and default parameters
├── requirements.txt     # Python dependencies
└── README.md            # This guide
```
---

## Requirements

Recommended Python version: (you can verify by running python3 --verison or by running "python --version")

```text
Python 3.10 or newer
```

---

## Quick Start — Pre-built Executable (no Python needed)

If you only want to **run** the simulation (for example, for grading), you do **not** need Python or any libraries installed:

1. Open the repository's **Releases** page:
   [`https://github.com/idozur3/KillWinnerCellAutomaton/releases`](https://github.com/idozur3/KillWinnerCellAutomaton/releases)
2. Under the latest release, in the **Assets** list, download **`KillTheWinner.exe`**.
3. **Double-click** the downloaded file. The Pygame window opens directly — no installation, no dependencies.

The executable is self-contained: Python and every required library are bundled inside it. If Windows SmartScreen shows an "unrecognised app" warning, click **More info → Run anyway** (this only happens because the exe is unsigned, not because anything is wrong).

To run from source instead, follow the platform-specific instructions below.

---

# First, clone the project.
# Intructions for Running on WSL / Ubuntu, For windows the instructions are below

These instructions are for Windows Subsystem for Linux using Ubuntu.

## 1. Open the project folder

Example:

```bash
cd ~/projects/Ex1BIOINFO
```

Or, if the project is inside the Windows file system:

```bash
cd /mnt/c/Users/YOUR_USERNAME/path/to/project-folder
```

For best performance, it is usually better to keep the project inside the Linux filesystem, for example under `~/projects/`.

---

## 2. Install Python and system packages

Run:

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv python3-tk -y
```

If the command `python` does not work on WSL, use `python3` instead.


## 3. Create a virtual environment

From inside the project folder:

```bash
python3 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

You should now see `(.venv)` at the beginning of the terminal line.

---

## 4. Upgrade pip

```bash
python -m pip install --upgrade pip
```

---

## 5. Install dependencies

```bash
pip install -r requirements.txt
```
---

## 6. Run the application

```bash
python main.py
```

If that does not work on WSL, use:

```bash
python3 main.py
```

The Pygame window should open with the simulation interface.

---


# Running on Native Windows

These instructions run the project directly in Windows using PowerShell.

## 1. Install Python

Download and install Python from the official Python website.

During installation, make sure to check:

```text
Add python.exe to PATH
```

After installation, open PowerShell and check:

```powershell
python --version
pip --version
```

---

## 2. Open the project folder

Example:

```powershell
cd C:\Users\YOUR_USERNAME\path\to\project-folder
```

---

## 3. Create a virtual environment

```powershell
python -m venv .venv
```

---

## 4. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then activate again:

```powershell
.\.venv\Scripts\Activate.ps1
```

---

## 5. Upgrade pip

```powershell
python -m pip install --upgrade pip
```

---

## 6. Install dependencies

```powershell
pip install -r requirements.txt
```
---

## 7. Run the application

```powershell
python main.py
```

A Pygame window should open.

---



# Building a Windows `.exe`

Build the `.exe` on **Windows**, not inside WSL. If you run PyInstaller inside WSL, it creates a Linux executable, not a Windows `.exe`.

## 1. Open PowerShell in the project folder

```powershell
cd C:\Users\YOUR_USERNAME\path\to\project-folder
```

---

## 2. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

---

## 3. Install dependencies

```powershell
pip install -r requirements.txt
pip install pandas
```

```powershell
pip install -r requirements.txt
```

---

## 4. Build the executable

Recommended debug-friendly build:

```powershell
pyinstaller --onefile --name KillTheWinner main.py
```

The executable will be created here:

```text
dist\KillTheWinner.exe
```

Run it:

```powershell
.\dist\KillTheWinner.exe
```

---

---

## 5. If the packaged app cannot find `plotter`

Because `plotter.py` is imported dynamically from inside the GUI, PyInstaller may sometimes miss it.

Use:

```powershell
pyinstaller --onefile --windowed --name KillTheWinner --hidden-import=plotter main.py
```

If you get missing package errors, use:

```powershell
pyinstaller --onefile --windowed --name KillTheWinner --hidden-import=plotter --hidden-import=pandas --hidden-import=matplotlib main.py
```

---

# Publishing a Release (Maintainers)

The `.exe` is intentionally **not** committed to the repository — build artifacts are large binaries that permanently bloat git history. Instead, each version's executable is attached to a **tagged GitHub Release**. This keeps the source repository small while still giving graders a one-click download (see *Quick Start* near the top).

## 1. Build the executable

Follow the *Building a Windows `.exe`* section above to produce:

```text
dist\KillTheWinner.exe
```

## 2. Tag the release commit

```powershell
git tag -a v1.0 -m "Kill the Winner v1.0"
git push origin v1.0
```

## 3. Create the release and attach the exe

**Option A — GitHub website:**

1. Go to the repository → **Releases** → **Draft a new release**.
2. Select the tag `v1.0` and add a title and short notes.
3. Drag `dist\KillTheWinner.exe` into the **Assets** box.
4. Click **Publish release**.

**Option B — GitHub CLI (`gh`):**

```powershell
gh release create v1.0 dist\KillTheWinner.exe --title "Kill the Winner v1.0" --notes "Interactive Kill the Winner cellular automaton."
```

The exe is now downloadable from the **Releases** page while the repository itself stays lean and source-only. To ship a new build later, repeat with the next tag (`v1.1`, `v2.0`, …).

---
