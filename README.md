# ESYS_OpenLauncher_Free

**ESYS_OpenLauncher_Free** is a free, open-source launcher for BMW E-Sys. It restores readable coding names in F- and G-chassis CAFDs using your own psdzdata and community-maintained definitions, and adds a set of useful tools directly inside E-Sys.

**Version:** `v0.9.12` · **Source / latest updates:** [GitHub main branch](https://github.com/roadray/ESYS_OpenLauncher_Free/tree/main) · **Releases:** [GitHub Releases](https://github.com/roadray/ESYS_OpenLauncher_Free/releases)


> **Documentation:** this README (setup, every ESYS_OpenLauncher_Free feature, the tools inside E-Sys, updating and contributing) and the [docs folder](https://github.com/roadray/ESYS_OpenLauncher_Free/tree/main/docs) ([BimmerCode Backup Editor](docs/BC_EDITOR.md)). The launcher's **Help → Documentation** menu opens this page.

Current psdzdata ships CAFDs with every FDL name trimmed to `.`. E-Sys then shows a tree of dots. ESYS_OpenLauncher_Free rebuilds what it can on your own machine:

- **Value labels from BMW's own coding rules.** Every value still carries the rule that selects it, and it's turned into readable text. For example `wert_02 [SA5AC]` means "value 2, coded when option 5AC is fitted". `[n/a here]` means the rule never applies to your reference vehicle class.
- **Names from the community.** `names\*.tsv` holds group, function and value names people have found: BimmerCode, screenshots, coding tables, backup diffs. Each name is keyed by CAFD id + datagroup + byte + mask, so it applies to every software version that has that function.
- **Contributed definition XMLs and cheat sheets.** `definitions\` holds definition files and cheat sheets people have shared, including the public community cheat sheets (GPL-3.0). `names\cheatsheet\` adds BMW names from a cheat sheet whose file can't be shipped. Their names are merged in the same way. A contributed definition is also used directly when your psdzdata doesn't have that CAFD version.
- **BMW's untrimmed names.** `definitions\untrimmed\bmw\` holds BMW's own group, function and value names (including the `aktiv` / `nicht_aktiv` labels of on/off options) from psdzdata old enough to still carry them: about 100,000 functions and 257,000 values across 249 CAFD ids. They're keyed by each datagroup's exact function layout, so they apply to every software version with that layout and never land where bits moved.
- **Names from E-Sys Plus's reference CAFDs.** E-Sys Plus shows names for newer, trimmed CAFD versions by looking them up by position in reference CAFDs of its own, so wherever BMW inserted a function, every later name lands on the wrong field. `definitions\untrimmed\transferred\` holds these names put back on the fields they belong to (`untrimmed.py realign`), for 317 CAFD ids: E-Sys 3.35.3 dumps plus Inspelning's E-Sys Plus 3.8.1 reads of every CAFD version ([discussion #9](https://github.com/shamair28/OpenCAFDMap/discussions/9)). A version gets one only where the field, all of its value codes and, for on/off flags, its coding rules and neighbouring fields match. Against BMW's own names, 99.5% agree. They're still always shown as unverified (see below).

  Both kinds are used twice: built into your definition DB (Backup Editor and E-Sys), and applied by the E-Sys agent at runtime, so even CAFD versions that were never exported get named when you open them.
- **Option titles.** FP criteria show the factory option's title (`SA5AC High-beam assistant`), from `data\sa_titles.tsv` or your own decrypted ISTA database.

- **BMW-style placeholders** for everything not named yet: `<Group>_<start>_<end>_<mask>`, e.g. `PfFesMaster_9_9_255`.

**A name ending in ` (?)` isn't proven for the CAFD version you have open: check it before coding.** It was found on another version, or E-Sys Plus transferred it, and the comment says which. Names without the mark are BMW's own for that layout, rows scoped to that version (`names\versioned\`, a definition made from that version), or your own `my_names.tsv`.

Everything above ships with the repo, so a fresh install sees every shared name. Only your private `my_names.tsv` and cheat sheets you add yourself stay local.

### Main series and E-Sys connection target

BMW gives every chassis two codes, and they often look alike. They come from different BMW data and go in
different places:

- **Main series** groups the CAFDs and vehicle profiles a chassis uses. E-Sys labels each CAFD you open for
  the main series of the car you are connected to: value labels, the option codes behind each value
  (`wert_02 aktiv [SA5AC]`), are worked out for it. **Build definitions** uses `"series"` in `config.json` (default `G020`). Names don't depend on it.
- **E-Sys connection target** is what you select in E-Sys when connecting. It's the first part of the car's I-step
  (`S18A-26-11-520` → `S18A`).

| Chassis | Main series (Settings) | E-Sys connection target |
|---|---|---|
| F82 (M4) | `F030` | `F020` (E-Sys lists it as `F20`) |
| F87 (M2) | `F020` | `F020` (`F20`) |
| G20 (3 Series) | `G020` | `S18A` |
| G80 (M3) | `G020` | `S18A` |
| G01 (X3) | `G001` | `S15A` |

The **E-Sys Open Connection target lookup** also accepts a full I-step such as `F001_26_03_550_V_004_000_000`, extracts `VehicleInfo=F001`, and always displays the matching Series list from the launcher's FA/KIS reference table. A missing or incomplete local PSdZData path is shown as a separate note and no longer hides the Series result.

![E-Sys 26.10 Open Connection: each TargetSelector line ends with the main series it covers, for example VehicleInfo=F020 // Series = F20, F21, F22, F23, F30, ... F82, F83, F87; the _DIRECT lines have none](docs/images/esys_open_connection.png)

With the wrong main series, E-Sys still shows the same names, but value labels lose their option codes or show
`[n/a ...]`: labelling one G20 CAFD as `F030` instead of `G020` kept all 3,056 names and changed 1,511 value labels
(`R_GANG_AKUSTIK_ENABLE`: `aktiv [SA807]` became `aktiv [n/a here]`).

### Coverage

The coverage bars below count CAFD ids by **main series**, not by E-Sys connection target: those with BMW's
own names, those with only E-Sys Plus's names (shown with ` (?)`, check before coding), and the rest, which
ESYS_OpenLauncher_Free names itself. A CAFD id counts when some of its functions are named, so this isn't the coverage of
every ECU or function on your car. For an F82's GHAS (`000007C3`), version 019.000.000 has names of its own
(`names\versioned\GHAS.tsv`).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/coverage-dark.svg">
  <img src="docs/images/coverage-light.svg" alt="E-Sys connection targets by chassis, including F82 under F020, followed by CAFD name coverage by main series: G-chassis 36% of CAFD ids with BMW's own names plus 48% with E-Sys Plus names, F-chassis 68% plus 28%." width="760">
</picture>

Not in the chart: BMW i (I001), Rolls-Royce (RR01/RR11/RR21), Motorrad (K-series) and the other ranges in psdzdata, where 109 of 195 CAFD ids (56%) have BMW's own names and 43 more (22%) E-Sys Plus names.

ESYS_OpenLauncher_Free works with any main series ([above](#main-series-and-e-sys-connection-target)). Most current CAFD versions are newer than the last psdzdata that carried names, so across every G020 CAFD version only about 0.5% of functions carry BMW's own names; about 56% carry a name marked ` (?)` (mostly E-Sys Plus's reference names, realigned). ESYS_OpenLauncher_Free dynamically calculates the rest: functions are named from their group, byte and mask, and values are labelled with their coding rules. Untrimmed dumps of CAFDs your series doesn't share with those raise its bar the most ([CONTRIBUTING.md](CONTRIBUTING.md)).

### Before / after
The same BDC NCD (CAFD 00007083) in E-Sys's FDL-Editor, first in stock E-Sys, then in E-Sys started from ESYS_OpenLauncher_Free:

| Stock E-Sys | With ESYS_OpenLauncher_Free |
|---|---|
| ![Stock E-Sys: every group, function and value is "."](docs/images/before.png) | ![With ESYS_OpenLauncher_Free: groups, functions and values are named](docs/images/after.png) |

It also includes a **BimmerCode Backup Editor**: edit parameters inside BimmerCode backups (iOS and Android) and write them out as new backups to restore from the phone.

> ESYS_OpenLauncher_Free is not affiliated with BMW. Contributed files in `definitions\` come from their contributors. Coding a car is at your own risk.

## The launcher

![ESYS_OpenLauncher_Free home: the E-Sys card with its version, Start E-Sys and the launch options as switches (name injection, labels on demand, additional utilities, FA / SVT auto-backup, clean boot), then status cards for psdzdata, E-Sys labels and the Backup Editor, and the BimmerCode, definitions and launcher cards](docs/images/launcher_home.png)

- **Home:** the E-Sys version and folder with **Start E-Sys**. The launcher closes as soon as E-Sys starts. E-Sys
  started from the launcher shows the launcher's own start screen and taskbar icon; started on its own, it looks as
  it always did.
- **Launch options** are switches, open on the first start; the launcher remembers whether you closed them.
  **Clean boot** starts `E-Sys.bat` as-is, without any launcher feature, for troubleshooting.
- **Status cards** for psdzdata, the E-Sys labels and the Backup Editor, and the **Launcher** card: the installed
  version and, when there is one, the update.

![ESYS_OpenLauncher_Free settings: the E-Sys card (folder, psdzdata, E-Sys language, window scale and color theme), cards for the workspace, BimmerCode backups, cheat sheets and ISTA DiagDocDb, the appearance swatches with the UI language, the chassis lookup and the advanced switches](docs/images/launcher_settings.png)

**Settings** are saved as soon as you change them (`config.json`):

- **E-Sys:** its folder, the psdzdata folder, E-Sys's language, and the **window scale and color theme** of the
  E-Sys window (dark or light, with a red, blue, green, orange or purple accent). The color theme works on every
  E-Sys version: E-Sys 3.x, 22.x and 24.x get the launcher's own copy of FlatLaf (`lib\flatlaf`, Apache 2.0).
- **Folders:** the workspace, BimmerCode backups, your own cheat sheets and an ISTA DiagDocDb, as cards: green when
  found, grey when not set, red when missing.
- **Appearance:** the launcher's theme (Blue is the default; Carbon, Light, Midnight and more) and its language
  (English, 한국어, 日本語, 中文, Español, Français, Русский, Deutsch). Tools inside E-Sys follow the same language.
- **Chassis lookup:** pick a chassis code to see its E-Sys connection target and main series.
- **Advanced:** export every CAFD version, try untested E-Sys versions, and E-Sys 26.x (Java 17) support.

E-Sys 3.x, 22.x, 24.x, 25.x and 26.x are all supported: every tool below, the cheat sheet window, FA options,
storage info and the SVT offline load work on each of them.

<table>
<tr>
<td><img src="docs/images/setup.png" alt="ESYS_OpenLauncher_Free setup: one dark window with the install folder, shortcut and start options, a blue progress bar and the log"></td>
<td><img src="docs/images/esys_splash.png" alt="The start screen E-Sys shows when it is started from ESYS_OpenLauncher_Free"></td>
</tr>
<tr>
<td>Setup and updates: one window in the launcher's colors</td>
<td>E-Sys's start screen when started from the launcher</td>
</tr>
</table>

## Requirements
- Windows with **E-Sys** and its **psdzdata** (the psdzdata folder E-Sys is set up with)
- **Python 3.10+** with tkinter (the python.org installer includes it). No extra packages needed; setup can install Python for you.

## Install
1. On the [**Releases**](https://github.com/roadray/ESYS_OpenLauncher_Free/releases/latest) page, download **`ESYS_OpenLauncher_Free-Setup.bat`** and double-click it. Windows may warn about a downloaded file: choose *More info* → *Run anyway* if you trust it.
2. Setup:
   - asks for an install folder (default `%LOCALAPPDATA%\ESYS_OpenLauncher_Free`; no admin rights needed)
   - checks for Python and offers to install it with `winget` if it's missing
   - downloads the latest release, verifies its SHA-256 checksum and installs it
   - creates **ESYS_OpenLauncher_Free** shortcuts on your Desktop and in the Start menu

**Offline setup:** each release can also be built as `ESYS_OpenLauncher_Free-Setup-vX.exe`, which installs without
an internet connection (Python, the standalone Nashorn and FlatLaf are inside). Run it again on a PC where the
launcher is installed to **reinstall, update or remove** it; it is also listed under *Apps* / *Programs and Features*.

**Upgrading:** press **Update launcher** in the launcher, or run setup again. Your `workspace\` and settings are kept. If the GitHub repository is private, sign in first with `gh auth login` (GitHub CLI) or Windows Git Credential Manager; the installer uses that existing login and does not save your token.
**Manual install:** extract `ESYS_OpenLauncher_Free.zip` from the release (or clone the repo) anywhere and double-click `OpenLauncher.bat`. ESYS_OpenLauncher_Free's **Desktop shortcut** button adds the icon shortcut.
**Uninstall:** *Apps* / *Programs and Features* → ESYS_OpenLauncher_Free, or run the setup EXE again and press
**Remove**. A setup.bat install: delete the install folder and the ESYS_OpenLauncher_Free shortcuts.

**Approval keys (optional, EXE builds only):** `installer\Build-EXE.ps1 -RequireLicense` makes a setup EXE and
launcher that run only with an approval key (`EOLF-XXXX-XXXX-XXXX-XXXX`), checked by your own approval server
(`server\worker.js`, a free Cloudflare Worker):
- a key works on one PC, the first it is entered on (identified by a hash of its BIOS and system disk IDs); that PC
  may remove and reinstall, any other PC is refused
- each key has a usage period (or none); the launcher asks the server at every start, so a period changed on the
  server applies at the next start; offline, the period it last received counts (signed, so it can't be edited)
- `python installer\license_tool.py init`, then `deploy` (after `npx wrangler login`) puts the server up;
  `license_tool.py shortcut` adds a Desktop shortcut to the key manager window (issue keys, change periods,
  release a PC, pause a key)
- the private key, admin token and server address stay in `Documents\ESYS_OpenLauncher_Free_license\`, never in
  the repository. Source and Setup.bat installs never ask for a key.

## Quick start
1. Open **ESYS_OpenLauncher_Free** (the shortcut, or `OpenLauncher.bat`).
2. Check the **E-Sys folder** (found automatically if it's in the usual place) in Settings. Leave psdzdata empty to use the one E-Sys is set up with. Settings are saved as you change them.
3. Pick your chassis in the **chassis lookup** in Settings to see its E-Sys connection target (`F020` for an F82, listed as `F20` in E-Sys). Press **Start E-Sys**, select the target in E-Sys when connecting, and open a CAFD. The tree shows names and labels without a full build.
   - The first start reads your psdzdata's FA→FP mapping once (about 20 seconds) so option codes like `SA5AC` show up.
   - A CAFD opened for the first time shows BMW's untrimmed names straight away. Within a few seconds its full definition is built in the background (every shared name, value labels from the coding rules, your `my_names.tsv`) and the tree updates by itself. Later opens are instant.
4. You don't need **Build definitions**: E-Sys builds each CAFD's definition when you open it, and the **BimmerCode Backup Editor** builds definitions for just the CAFDs in your backups (usually under a minute). A full build (half an hour or more) is only for the command-line search tools.

Optional settings:

| Setting | Use |
|---|---|
| **BimmerCode backups** folder | Your car's exact CAFD versions are always exported, and the Backup Editor can import the backups. |
| **Cheat sheets** folder | Extra FDL cheat-sheet XMLs you have (the public community sheets are already included). Imported locally only, never shared. |
| **Export every CAFD version** | Exports all versions instead of the newest 3 plus the versions in your E-Sys SVT/CAF/NCD folders and your backups. |

After editing names, press **Apply names** (a few seconds), then reopen the CAFD in E-Sys.

## Updating definitions
New names and definition files are merged into the repo all the time; you don't need to reinstall to get them. ESYS_OpenLauncher_Free's **Definition updates** button:

- **Check for updates.** Also runs quietly when ESYS_OpenLauncher_Free opens. The label shows your installed definitions version and the latest available one.
- **Update now.**
  1. Downloads the latest `names\`, `definitions\` and `data\` from GitHub and verifies every file against the published checksums.
  2. Backs up any of your own edits to those folders (to `workspace\backups\`) and swaps the new files in.
  3. Re-applies names so E-Sys and the Backup Editor use them straight away.
- **Definitions up to date.** Nothing to do; clicking checks again.

Your workspace (DB, settings, `my_names.tsv`) is never touched.

**Launcher updates** are checked automatically shortly after ESYS_OpenLauncher_Free opens. A normal install follows the latest commit on GitHub's `main` branch (preview installs follow `v0-testing`), so new commits are detected even before a tagged Release is published. **Update launcher** downloads the exact commit archive and the current setup script, then updates this install folder in place. ESYS_OpenLauncher_Free closes and starts again after setup. Your `workspace\` and `config.json` are kept. Close E-Sys first. Any edits you made in `names\`, `definitions\` or `data\` are backed up to `workspace\backups\` first.

**Git clones** follow `origin/main` instead of releases:
- **Update launcher** runs `git pull --ff-only`, then restarts ESYS_OpenLauncher_Free.
- **Force update** also works when a plain pull can't run (local edits or commits). It first saves everything, then moves `main` to `origin/main`:
  - uncommitted changes go to a git stash (`git stash list`);
  - local commits get a branch named `openlauncher-backup-<time>`.

  `workspace\` and `config.json` are git-ignored and never touched. A git clone is updated with `git pull --ff-only`. Command line: `python ocm\updater.py [--update]`.

The definitions version (`definitions.json`, e.g. `2026.11.09.1`) is bumped automatically on GitHub after every merged contribution.

## How the labels get into E-Sys (and why it can't conflict with other launchers)
ESYS_OpenLauncher_Free **only runs inside an E-Sys it starts itself**: ESYS_OpenLauncher_Free's **Start E-Sys** button, or `Start-ESys-ESYS_OpenLauncher_Free.bat`.

- It starts a **new** E-Sys process from E-Sys's own JRE, classpath and VM options, read from your E-Sys version's own `E-Sys.bat` (only the classpath, working folder, `-X`/`-D` options and main class are taken; other additions such as `-javaagent` are left out). Java's JavaScript runner is the entry point: built-in Nashorn on Java 8–14, or standalone Nashorn on Java 15+ (downloaded from Maven Central into the launcher's `runtime\\nashorn` cache on first use). [`esys/bootstrap.js`](esys/bootstrap.js) loads [`esys/agent.js`](esys/agent.js), then calls E-Sys's normal main class.
- **Nothing is installed into E-Sys**: no edited `.bat`, jar, config file, `-javaagent` hook or environment variable. The E-Sys folder is only read. E-Sys started any other way (`E-Sys.exe`, `E-Sys.bat`, another launcher) never sees our code.
- Both scripts **refuse to run** unless ESYS_OpenLauncher_Free's `-Docm.launcher=1` switch is present.
- The agent only **renames tree nodes in memory** (group, function and value names). It never changes coding data, NCDs or anything E-Sys sends to the car. The only files it writes in E-Sys's data folder are the FA / SVT backups (below). If it fails to load, E-Sys starts normally without labels.
- When you open a CAFD that has no definition file yet, the agent saves that CAFD as E-Sys loaded it to `workspace\runtime_cafd\` and runs [`ocm/runtime_defs.py`](ocm/runtime_defs.py) on it, the same labelling code as **Build definitions**. Everything stays on your machine. **Apply names** refreshes these definitions too.
- The agent also adds an **ESYS_OpenLauncher_Free** section to E-Sys's left navigation bar ([`esys/tools.js`](esys/tools.js), below). It's only in E-Sys started by ESYS_OpenLauncher_Free.

**E-Sys versions:** the original in-E-Sys tools were tested with E-Sys 25.10 (Java 11) and 3.35.3 (Java 8). Java 15+ no longer bundles Nashorn, so ESYS_OpenLauncher_Free now prepares standalone Nashorn 15.7 and its ASM dependencies for Java 17-based E-Sys 26.10. This removes the JavaScript-runner startup blocker without changing E-Sys files. The 26.10 launch path is added, but still needs validation against an actual 26.10.01 installation; Cheat Sheet Apply remains guarded on untested versions unless **Try anyway** is enabled. The launcher reads each installation's own `E-Sys.bat`; legacy 3.x scripts that invoke `java.exe` and newer scripts that invoke `javaw.exe` are both recognised, while Java 8 keeps its built-in Nashorn runtime. Labels (including definitions built on demand) work on both legacy CAF models and the newer CAF model, subject to the E-Sys API being compatible. The ESYS icon and animated startup screen are generated locally by the launcher. The ESYS_OpenLauncher_Free navigation section (Compare NCD, Cheat Sheet) requires the compatible E-Sys navigation bar.

**Other E-Sys versions** (for example 22-24 or 26) are tried rather than blocked. Labels, Compare NCD, the Cheat Sheet window and the FA/SVT backup run wherever E-Sys has what they need, and switch themselves off (with a line in `agent.log`) where it doesn't. Only Cheat Sheet **Apply**, which edits through E-Sys's FDL Editor, is held back on versions ESYS_OpenLauncher_Free wasn't tested with: tick **Try anyway** in ESYS_OpenLauncher_Free to allow it there.

**Logs** are in `workspace\logs\`: `esys.log` (E-Sys's own output for the latest start, previous one in `esys.prev.log`; attach it to bug reports), `agent.log` (labels and tools), `runtime_defs.log` and `decrypt.log`. If E-Sys fails while starting, it closes instead of leaving the splash screen up, and ESYS_OpenLauncher_Free shows the reason.

If you use a commercial launcher, keep using it as before. It runs its own E-Sys without ESYS_OpenLauncher_Free; use ESYS_OpenLauncher_Free when you want the labels.

## Tools inside E-Sys
E-Sys started by ESYS_OpenLauncher_Free has an **ESYS_OpenLauncher_Free** section at the bottom of its left navigation bar.

**Compare NCD.** Two NCD files side by side, with the same names and value labels as the FDL editor.
- **NCD File 1** / **NCD File 2**: the file pickers open in E-Sys's CAF folder. **Compare** lines both files up function by function (group, byte, mask), so two versions of the same CAFD compare too.
- **NCD 1 is on the left and NCD 2 on the right.** Every function whose value differs is red on the right, and both sides scroll together. **Differences only** hides the identical rows.
- **Save diff** writes the differences as a tab-separated file (`NCD_diff_<cafd>_<v1>_vs_<v2>.tsv`). It opens in Excel or any editor: a `#` header with both files and CAFD versions, then one row per difference (`status`, `cafd_id`, `address`, `group`, `function`, `start`, `end`, `mask`, `hex1`, `value1`, `hex2`, `value2`).
- **Without a definition for that CAFD version**, the panel decrypts the CAFD with E-Sys's own PsdZ and builds the definition first (a few seconds, the same way as above).
- **Read-only:** Compare NCD never writes an NCD. To change coding, use the FDL editor as usual.

**Cheat Sheet.** E-Sys's own FDL Editor on the left, cheat sheets on the right.

![Cheat Sheet in E-Sys 26.10: the FDL Editor with a BDC_BODY3 NCD open and its groups named, Storage Info next to Default Values and Parameter in the Filter, and the Available Cheat Codes pane on the right with filters and Apply / Review](docs/images/esys_fdl_cheatsheet.png)

- **The editor is E-Sys's real FDL Editor module:** load, edit, save and code exactly as usual. An NCD you opened with Coding's **Edit NCD** stays open when you switch to Cheat Sheet.
- **Sources:** the right pane lists every cheat sheet entry for the CAFD that's open: every FDL cheat sheet in `definitions\` (the community sheets and contributed ones) and the sheets in your **Cheat sheets** folder. Values can be value names (`aktiv`), hex (`07`) or byte lists for whole records (`04, 52, 44, ...`).
- **Each entry is checked against the open CAFD version:**
  - ✓ **compatible**: the function is at that group, byte and mask, and the value is one of its values. Values given by name, like `aktiv`, are matched through the labels.
  - ● **already set**: the open NCD already has that value.
  - ◐ **partly compatible**: only some steps fit this version.
  - ✎ **custom value**: a raw value that isn't one of the function's preset values, for example a modified light record. Its length is checked against the function.
  - ✗ **not for this version**: the function or value doesn't exist here.
- **Filters:** compatible entries only or all, one sheet or all of them, and a search box. Selecting an entry shows its steps: group, BMW function name, byte and mask, current value, target value and the sheet's comment.
- **Go to** selects the function in the FDL tree.
- **Apply** sets the entry's values in the FDL editor through E-Sys's own edit path. A preset value is picked from the value list; a custom value is entered in the raw value field (`Werte=`), and E-Sys's parsed result is checked byte for byte. Only the NCD open in the editor changes, and E-Sys marks it as modified. Saving and coding stay with you, as usual. Steps that don't fit are skipped and listed.

**FDL Cheat Address.** Make your own cheat sheet entry from an NCD.

![FDL Cheat Address in E-Sys 26.10: a BDC_BODY3 NCD as a tree (group 3001 EnergyManager with each function's byte / mask = current value and its values), the chosen functions with their values on the right, and the OUTPUT with description, author, series and the cheat sheet XML, Copy and Save XML](docs/images/esys_fdl_cheat_address.png)

- **NCD file → Load:** the CAFD as a tree like E-Sys's FDL Editor: CAF > Daten > group (`3001 EnergyManager, 4A`) >
  function with its byte / mask and current value > its values, with **Search for** above it.
- **Add** takes the selected functions (or a whole group); double-clicking a value adds the function with that value.
  Pick or change each function's value in **Chosen functions**; **Remove** and **Clear** take them out again.
- **OUTPUT** writes the cheat sheet XML as you go (`<cafd>` / `<code description>` / `<group>` /
  `<function start end mask>value</function>`), with your description, author and series.
  **Copy** puts it on the clipboard; **Save XML...** writes a cheat sheet file into your cheat sheets folder, which the
  Cheat Sheet window reads.
- Read-only for the NCD: it is never changed. The window follows the launcher's language; CAFD, function and value
  names stay as the definition has them.

**FA Helper.** A vehicle order (FA / VO) editor: options (SALAPA), HO-words and E-words as tick lists with their titles, checked as you edit.

![FA Helper in E-Sys: a G20 FA with two conflicts flagged in red (two sound systems, two transmissions) and Check CAFDs listing the CAFDs this psdzdata doesn't have](docs/images/fa_helper.png)

**FA options.** Right-click an FA in E-Sys's FA tree → **Options...**: its options (SALAPA), HO-words and E-words
with their titles, ticked when they are in the FA, and what each one is for that type key (optional, standard, not
in that build month). The **Title language** list switches the titles to any launcher language; **Apply to E-Sys FA**
writes the ticks back into E-Sys's FA. Right-clicking a node that has no options leaves the menu item greyed out.

![FA options in E-Sys: the FA summary (type key, series, model, market, build month), a search box, Only options for the type key and Only options in the FA, the Title language list, and options with their code, English title and status for the type key](docs/images/esys_fa_options.png)

- **Read from E-Sys** takes the FA open in Coding or the FA editor; **Open FA file...** loads one from disk. Your edits stay in the helper until you apply them.
- **Checked live:**
  - the type key and its build date;
  - each option against what's offered for that type key and when (standard / optional, with production windows);
  - two options from one class (for example 2TE and 2TB, two transmissions) are flagged as a conflict.
- **Check CAFDs (PsdZ)** calculates the target SVT for the edited FA at the chosen I-step and lists every CAFD your psdzdata doesn't have, with the option that brought it in.
- **Apply to E-Sys FA** hands the edited FA to E-Sys's FA editor, which marks it "updated, not saved". Saving it and writing it to the car stay in E-Sys, as usual. **Save FA as...** writes it to a file instead.
- **Data:** everything it needs ships with ESYS_OpenLauncher_Free in `data\fa\` (8,456 type keys, built from ISTA and KIS) and updates through **Check for updates**, so it doesn't depend on how old your psdzdata is. The CAFD check uses your own psdzdata through E-Sys's PsdZ.

**DTC.** Read the car's fault codes (DTCs) in E-Sys, and clear them after coding. E-Sys doesn't clear faults after **Code**; BimmerCode does, and DTC does the same.

![DTC in E-Sys: faults per module with their code, status (stored, present, pending) and text; a module that refused the read and modules without faults below](docs/images/dtc.png)

- **Read faults:** connect E-Sys to the car as usual (**Open Connection**), open **DTC** in the ESYS_OpenLauncher_Free section and press **Read faults**. Every module that answers is listed:
  - **Module:** the module's name from E-Sys's SVT when you've read it, otherwise its usual name at that address; **Address:** its diagnostic address; **Fault code:** as the module reports it.
  - **Status:** **present** (the fault is there right now), **stored** (it was there and is remembered) or **pending** (seen, but not confirmed yet).
  - **Description:** the fault's text in English or German (follows E-Sys's language); `-` when there's no text for that code. Where ISTA has more than one text for a code at that address, the most common is shown and the others are in its tooltip.
  - Modules with faults come first, then modules that refused the request, then modules without faults (green).
- **Clear all faults...** asks first, then sends one "clear all faults" request to every module (`14 FF FF FF`), the same request BimmerCode sends after coding, and reads the faults again. A module that doesn't answer gets the request on its own.
  - Faults that are still there come back: clearing only removes what's stored. Fix the cause first.
  - **Also clear info memory** (off by default) also clears BMW's info memory (Infospeicher), which keeps notes that aren't faults.
  - Coding data, the FA and the SVT aren't touched.
- **Connection:** DTC uses the car E-Sys is connected to. A car's gateway takes one diagnostic connection at a time, so while E-Sys is connected, DTC borrows E-Sys's connection for a moment: it closes it, reads or clears, and opens it again with the same settings. If E-Sys's connection can't be opened again, DTC says so: use **Open Connection** in E-Sys.
  - The **Gateway** field shows the address DTC used. **From E-Sys** fills it from E-Sys's connection; you can also type an address, for example `tcp://169.254.0.8:6801`.
  - DTC doesn't start while E-Sys is busy (coding, flashing).
- **Fault texts** ship with ESYS_OpenLauncher_Free in `data\dtc\`, built from ISTA, and update through **Check for updates**. Nothing from ISTA is needed on your PC.

**FA / SVT auto-backup.** Every FA and SVT that E-Sys reads from the vehicle is saved as a copy in E-Sys's data folder (`Path.Home`, for example `H:\Data`), with no button to press:
- **FA:** `FA\FABak\<series>_<last 7 of VIN>.xml`; **SVT:** `SVT\SVTBak\<series>_<last 7 of VIN>.xml`. The files are E-Sys's own FA / SVT XML, so **Load** opens them like any other.
- **Covered:** Vehicle Order **Read** and SVT Actual **Read (VCM)** / **Read (ECU)** in Coding, and the FA and SVT editors. Files you **Load** aren't copied, and neither is the calculated SVT target.
- **Older backups are kept:** if the backup for that car already exists with different content, it's renamed to `<name>_<date-time>.xml` first. Reading an unchanged car again doesn't add a copy.
- **Log:** every backup is written to `agent.log`. Tested on E-Sys 25.x; on other versions it's tried too (see E-Sys versions above), so check the folders after your first read.

## BimmerCode Backup Editor
ESYS_OpenLauncher_Free → **BimmerCode Backup Editor**. Pick a backup, find a parameter by name, stage values, and **Write new backup**. Your original backups are never modified. Every new backup is a byte copy with only the edited coding bytes changed, verified after writing. Read [docs/BC_EDITOR.md](docs/BC_EDITOR.md) before restoring one.

![BimmerCode Backup Editor: backups on the left, the BDC_BODY3 parameters with BMW names in the middle, and the selected parameter's values (wert_01 aktiv, wert_02 nicht_aktiv) on the right](docs/images/bc_editor.png)

## Contributing names
The names are the heart of the project, and every name helps everyone with that ECU. See [CONTRIBUTING.md](CONTRIBUTING.md). In short:

1. Add a row to `names\<ECU>.tsv`, or a definition XML / cheat sheet to `definitions\`.
2. Say where the names come from.
3. Run **Check contributions**.
4. Open a pull request.

## Command line
```
python ocm\pipeline.py build | names | check     same as ESYS_OpenLauncher_Free's buttons
python ocm\esys.py launch                         start E-Sys with ESYS_OpenLauncher_Free
python ocm\runtime_defs.py --all                  rebuild the definitions E-Sys made on demand
python ocm\defdb.py search 5AC --cafd 000043AF    query the definition DB
python ocm\bc_tool.py show latest:BDC_BODY3 --group 3221
python ocm\cod_import.py --sheet                  BimmerCode backup diffs -> a sheet to name
python ocm\check_names.py --db                    which names match your DB
```

## Layout
```
OpenLauncher.bat           ESYS_OpenLauncher_Free (openlauncher.py)
Start-ESys-ESYS_OpenLauncher_Free.bat E-Sys with labels, using the saved settings
names\                     community names (CC0)          <- contributions go here
  cheatsheet\              BMW names from a cheat sheet that can't be shipped
definitions\               contributed definition XMLs (no cheat sheets are shipped)   <- and here
definitions.json           definitions version + checksums (bumped by GitHub; used by the updater)
data\                      FP criteria labels, SA option titles, ECU names, reference vehicles (contexts)
esys\                      bootstrap.js + agent.js and the E-Sys tools (tools, cheatsheet, cheataddr, fahelper, dtc, backup,
                           svt_offline, theme, i18n, splash), decrypt.js (headless), test_agent.js
ocm\                       Python tools: build_defdb, export_defs, rules, defdb, bc_tool, bc_gui, ...
docs\                      Backup Editor guide, examples
assets\                    ESYS_OpenLauncher_Free icon (make_icon.py redraws it)
lib\flatlaf\                FlatLaf (Apache-2.0): E-Sys color themes on E-Sys versions that don't ship it
installer\                 ESYS_OpenLauncher_Free-Setup.bat/.ps1, release builder, offline setup EXE builder (Build-EXE.ps1)
                           and approval keys (license_tool.py)
server\                    approval server for -RequireLicense builds (worker.js; dev_server.mjs runs it locally)
workspace\                 (created locally, git-ignored) DB, decrypted cache, definitions, runtime_cafd, logs, backups
```

## Licence
Code: MIT ([LICENSE](LICENSE)). Names in `names\`: CC0 ([names/LICENSE](names/LICENSE)), so anyone can reuse them. Files in `definitions\` keep the licence stated in them; otherwise CC0.

## Changelog

**v0.4.0:** Removed the launcher-side TargetSelector lookup and its formatter. Expanded shared UI translations for Korean, English, Japanese, Chinese, Spanish, French, Russian, and German. The E-Sys TargetSelector window itself has not yet been modified by this release.

**v0.4.7:** The E-Sys FDL tree now shows each function's storage info next to its name, e.g. `[B9 M:0F]` (byte 9, mask 00001111b) or `[B12-15 M:FF]`. Display only: names and coding data are unchanged. Turn it off with the launch option `-Docm.feature.storageinfo=0`.

**v0.4.8:** E-Sys's own storage info (SpeicherInfo in the CAF / FDL tree) works again on E-Sys versions whose E-Sys.bat no longer loads `psdz-wizard.jar` (3.34, 3.36, ...): the launcher finds the jar in `%SP%\environment` / `lib\environment` and adds it to the classpath itself (E-Sys.bat is not changed). Turn on *Options > Settings > Options > Show function's memory layout in CafView* once in E-Sys. When the jar is loaded, the v0.4.7 `[B.. M:..]` tags are left off.

**v0.4.9:** Launcher window: no more cut-off text. The sidebar is as wide as the app name and GitHub link need (the smallest window grows with it), and descriptions, status lines and the update notes wrap to the space they really have instead of a fixed width, so longer translations (Korean, ...) fit.

**v0.5.0:** Menu bar (File, Tools, Updates, View, Help) with every launcher action, About, and **Help > Uninstall**: after you confirm, ESYS_OpenLauncher_Free closes and deletes its install folder (settings, names, definitions, logs and the workspace inside it) and its Desktop / Start menu shortcuts; E-Sys, psdzdata, Python and your backups stay, and a git clone is never deleted. The launcher window is now translated in every UI language (Settings help texts, status lines and launch options were partly left in English), the BimmerCode Backup Editor follows the UI language, and Settings help texts wrap to the field width again.

**v0.5.1:** Setup and launcher updates show a window instead of a console: choose the install folder (Browse...), the shortcuts and "start the launcher when done", then follow the progress bar and log; errors are shown in the window with an "Open log" button. Updates from the launcher open the same window, which closes by itself and starts the new version. The window follows the launcher's UI language (Korean or English). In CI, or with `OCM_SETUP_NOGUI=1`, setup still runs in the console.

**v0.5.2:** The setup / update window follows the Windows display language (English, Korean, Japanese, Chinese, Spanish, French, Russian, German; others show English), including its progress log and error messages, with a matching UI font. The window shows the versions: the setup's own version in the title and "Setup vX · Installed: vY → New: vZ" under the description (the installed version follows the chosen folder; the new one is filled in once it's downloaded).

**v0.5.3:** Setup fixes: the console window behind the setup window is hidden right away (it stayed open on Windows 11), and the window really follows the Windows display language: it asks Windows for it, because after the setup BAT switches the console to UTF-8 PowerShell reported English on a Korean Windows.

**v0.5.4:** Storage info in the FDL editor like E-Sys 3.x: E-Sys 26.x no longer shows the "SpeicherInfo" branch under a function (Start / Ende / Groesse / Maske), so the launcher adds it from E-Sys's own tree nodes (caf1, caf2 and caf3 CAFDs; read-only, the CAF data is not changed). A "Storage Info" check box in the editor's Filter group shows or hides it. The `[B.. M:..]` tags remain only as a fallback.

**v0.5.5:** The Cheat Sheet pane next to the FDL editor fits the window: it no longer asked for more height than the screen has, which made E-Sys scroll the whole editor so the Go to / Apply buttons were only reachable by scrolling.

**v0.5.6:** Cheat Sheet: a check box in front of every entry picks several entries at once (ticks stay while you change the search or sheet filter, so entries from different searches can be combined); "Check all shown" ticks everything the list shows, and Space ticks the highlighted rows. Go to / Apply work on the ticked entries; with nothing ticked the highlighted rows count as before.

**v0.5.7:** Open Connection (E-Sys 26.x, Swing) lists the chassis behind every target: "TargetSelector: Project=F001_26_03_550_V_004_000_000, VehicleInfo=F001 // Series F01, F02, F03, F04, F07, RR4, RR5, RR6" (from psdzdata's type-key tables, display only). The SWT dialog of older E-Sys versions shows the same text.

**v0.5.8:** Open Connection: the `VehicleInfo=..._DIRECT` rows no longer get the "// Series ..." text; only the normal target rows do.

**v0.5.9:** Home fits on one screen without its scrollbar: tighter spacing, the launch-option summary beside its toggle, the install date only once (in Updates), the preview button beside the launcher button (its note is a tooltip), and the window opens as tall as Home needs where the screen allows.

**v0.6.0:** Renamed everywhere to ESYS_OpenLauncher_Free: the release asset is now `ESYS_OpenLauncher_Free.zip` (+ `.sha256`), `Start-ESys-OpenCAFDMap.bat` is `Start-ESys-ESYS_OpenLauncher_Free.bat`, and window titles, E-Sys panels, logs and file headers say ESYS_OpenLauncher_Free. Links to the upstream project's repository and documentation and the original copyright notice are unchanged.

**v0.6.1:** The rest of the old name is gone: Help → Documentation opens this README instead of the upstream project's docs site, the screenshots in `docs/images` show ESYS_OpenLauncher_Free, and the version line at the top of this README is current. The Nashorn download for Java 15+ E-Sys still comes from the upstream repository (a fixed commit, every file checked by SHA-256).

**v0.6.2:** The Cheat Sheet pane is laid out as "Available Cheat Codes": a Select / Description list (status shown by the text colour and tooltip; a click on Select ticks all shown, a double click goes to the function), Filter, By Series and By Author (from the sheets' `series` and `author`), a message area, and Refresh / Apply / Review / Auto Fetch Codes. Review lists what the ticked codes would change without changing anything; with Auto Fetch Codes off a newly opened CAFD waits for Refresh.

**v0.6.3:** Fixed: after unticking **Storage Info** in the FDL editor's Filter, ticking it again didn't bring SpeicherInfo back. The branch is now taken out of both of E-Sys's child lists of a function (the shown one and the full one its filters rebuild from), so it is added again when ticked. Also in E-Sys's own FDL-Editor (Editors & Viewers): a failure there no longer switched the SpeicherInfo branch off for the rest of the session (that CAFD alone falls back to the `[B.. M:..]` tags), the tags follow the Storage Info check box, sit only on the function's own row (not on Anlieferungswert / wert_.. below it) and disappear once the branch is in use.

**v0.6.4:** Cheat Sheet **Auto Fetch Codes**: ticked, the codes of the CAFD open in the FDL editor are read (right away and for every CAFD opened); unticked, no codes are read and the list stays empty until it is ticked again or Refresh is pressed.

**v0.6.6:** Rolled back v0.6.5: the cheat code pane no longer docks next to E-Sys's own Editors & Viewers > FDL-Editor; it opens from the ESYS_OpenLauncher_Free section's Cheat Sheet as in v0.6.4. Everything else is the same as v0.6.4.

**v0.6.7:** The shipped cheat sheets were removed (`definitions\community-cheatsheets\` and the contributed FLM2 sheet): the Cheat Sheet window lists only the cheat sheets in your own folder (`cheat_sheets_dir`). A definitions update removes them from existing installs too (the previous files are kept under `workspace\updates\previous-...`).

**v0.6.8:** The cheat code list's title is just "Available Cheat Codes" (the CAFD name and the counts after it were removed).

**v0.6.9:** The cheat code pane docks next to E-Sys's own Editors & Viewers > FDL-Editor again (as in v0.6.5), and the ESYS_OpenLauncher_Free section keeps its Cheat Sheet button. v0.6.5 used a Java shorthand (`System`) that cheatsheet.js doesn't declare, so the file failed to load and both the button and the window were gone; it now uses `java.lang.System`, the auto-dock can't stop the window, and a test fails on any such shorthand. `-Docm.cheatAutoDock=0` turns the auto-dock off.

**v0.7.0:** The cheat code pane really docks next to Editors & Viewers > FDL-Editor: the editor is now recognised by the "Storage Info" box the agent puts in its Filter, not by E-Sys's module bookkeeping, which never matched on E-Sys 26.x in v0.6.9. agent.log says, once per view, what was on screen and whether it docked (`Cheat Sheet: view ...`).

**v0.7.1:** One launcher at a time: starting ESYS_OpenLauncher_Free again (desktop shortcut, OpenLauncher.bat, Start menu) while it is open shows "ESYS_OpenLauncher_Free is already running." in the launcher's language and brings the open window to the front (restored if minimised) instead of opening a second window. A restart after a launcher update waits for the old window to close.

**v0.7.2:** The FDL-Editor auto-dock no longer gives up at E-Sys start: before E-Sys's main window exists it just waits (v0.7.0/v0.7.1 logged "could not dock ... NullPointerException" a second after start and never tried again). A real docking error is retried up to 3 times.

**v0.7.3:** Cheat sheets without restarting E-Sys: the Cheat Sheet window reads the cheat sheet folder from the launcher's config.json, so a folder set or changed in the launcher's Settings is used by Refresh, and about every 5 s the window notices a changed folder or changed / added XML files and reads them again by itself.

**v0.7.4:** Changing the language in Settings no longer restarts the launcher: the window is rebuilt in place in the new language (same page, log and update states kept), and E-Sys's Cheat Sheet window reads `ui_language` from config.json and switches within a few seconds, without restarting E-Sys.

**v0.7.5:** Setup installs only what the launcher needs: tests, .github, installer\, CONTRIBUTING.md, docs\images and unused pictures/tools in assets\ are no longer copied (and an update removes them from older installs; config.json and workspace\ stay). The release zip leaves out the same files. The setup window's version line shows only installed -> new version (the installer's own version stays in the title).

**v0.7.6:** Setup window says "Current version" instead of "Installed". An open dropdown in Settings no longer moves the page when the mouse wheel turns over its list. The Cheat Sheet list is sorted by name (A-Z, numbers in number order) and a code keeps its place after it is applied; the Series and Author filters use the same order.

**v0.7.7:** Nine more launcher color themes (Forest, Violet, Rose, Sunset, Nord, High contrast, Sky, Mint, Sand). New Settings > E-Sys color theme: E-Sys 26.x's own window (FlatLaf) in Light, Dark, IntelliJ, Darcula, macOS Light/Dark or Dark/Light with a red, blue, green, orange or purple accent, applied to the open E-Sys within a few seconds (esys/theme.js); "E-Sys default" puts E-Sys's own look back. Settings > Main series shows the vehicle series like E-Sys's Open Connection list (F001 // F01, F02, F03, F04, F07, RR4, RR5, RR6), lists every main series in psdzdata's tables, and fills in the series for a code typed in.

**v0.7.8:** A simpler, cleaner look: new default theme "Carbon" (charcoal with an orange accent), a sidebar with an accent bar on the open page and no dotted focus box, and a new app icon (an orange "E" on a dark rounded square) for the window, taskbar, shortcuts and splash screen; installed icons are redrawn once. The launcher no longer shows GitHub addresses: the sidebar link, Help > GitHub repository / Release notes and the address in About are gone, and Help > Documentation opens the README in the install folder. Updates still come from the same place.

**v0.7.9:** New launcher layout: a slim icon rail (Home, Settings, Activity) with the logo and version, a dark menu strip instead of Windows' white menu bar, icon buttons at the top right (check for updates, launcher update, workspace folder, documentation), and launch cards on Home (E-Sys with its version and main series, and the BimmerCode Backup Editor). An open drop-down list no longer lets the page move under it, wherever the mouse wheel is turned.

**v0.8.0:** The Desktop and Start menu shortcuts show the new icon: on its first start after an update the launcher points them at an icon file named after the icon style and asks Explorer to redraw, because Windows otherwise keeps the old picture it cached for the shortcut. Create desktop shortcut uses the same file.

**v0.8.1:** New tool in E-Sys's ESYS_OpenLauncher_Free section: **FDL Cheat Address**. Pick an NCD file, filter and add the functions you want, choose each one's value, and the OUTPUT shows the cheat sheet XML (`<cafd>` / `<code>` / `<group>` / `<function start end mask>value</function>`) with a description, author and series; Copy puts it on the clipboard, Save XML writes a cheat sheet file (into your cheat sheet folder) that the Cheat Sheet window reads. Home no longer has the "Try the preview" button (a preview install still shows Back to stable).

**v0.8.2:** FDL Cheat Address shows the CAFD as a tree like E-Sys's FDL Editor: CAF [CAFD_xxxxxxxx] > Daten > "3000 EcuHwConfiguration, 16" (group, size) > function (byte / mask = current value) > its values, with "Search for" above it. Add takes the selected functions (or a whole group); double-clicking a value adds the function with that value.

**v0.8.3:** No Windows title bar on the launcher: the dark menu strip at the top shows the name and version with minimize, maximize and close buttons, and moves the window when dragged (double-click maximizes). The window keeps its taskbar button, Alt+Tab, resizing and Win+arrow snapping.

**v0.8.4:** FDL Cheat Address uses the launcher's language (8 languages) and follows a change in the launcher's Settings within a few seconds without restarting E-Sys; the loaded NCD, search, chosen functions and description are kept. CAFD, function and value names stay as the definition has them, and the XML is unchanged.

**v0.8.5:** The Cheat Sheet list shows the cheat codes in the order they are written in the sheet files (sheets by file name, codes as written in each sheet) instead of by name; a code still keeps its place after it is applied. The Series and Author filters stay in name order.

**v0.8.6:** The Cheat Sheet list follows the sheet's layout: title lines (" ㆍSport Plus mode") and spacer lines, written as codes with no group id, are shown in place in bold, without a check box, above their "├ / └" codes; they are never ticked, applied or reviewed. A title shows when one of its codes fits the open CAFD version (or the filter); searching for a title shows all its codes; a title with no codes under it is a note and shows when no filter is set.

**v0.8.7:** Cheat Sheet **Review** opens a "Cheat Sheet Review" window listing every function of the ticked codes (FDL group and function / Current Value / New Value / Comment); **Apply** writes one blue line per function ("3221 PfFesMaster, 24 > FesSportWorldMode1 |> 02") and then "Done.". The vehicle order trees (Coding > Vehicle Order, VCM > Vehicle Order (File), the FA editor) show each SALAPA option with its title ("1CB - CO2 content"), from `data\fa\codes.tsv.gz` or `data\sa_titles.tsv`; display only, the FA is unchanged.

**v0.8.8:** Launcher updates no longer depend on GitHub's API limit (60 anonymous requests an hour per internet address, shared by an office network): when the API refuses, the update check reads the latest commit and release tags from the repository's git refs, setup downloads the installer from the main commit's raw file and the source zip from codeload.

**v0.8.9:** Coding's SVT Actual / Target "Load" opens an SVT file without a vehicle connected (E-Sys's own load, minus the vehicle update; with a vehicle E-Sys loads as before). E-Sys's SVT trees show what each line is: an ECU as "AAG [0x71] - Trailer module" (title by diagnostic address, German or English by the launcher's language) and each part as "BTLD_00001FFD_007_039_008 > Bootloader NBTEVO (scharfsign.)", the description KIS keeps for that SGBM version, read only from the psdzdata's kiswb in the background and cached in the workspace; without one, what its process class is, in the launcher's language. Display only: the SVT is not changed.

**v0.9.0:** An E-Sys started by ESYS_OpenLauncher_Free shows it in its window title: "ESYS_OpenLauncher_Free E-Sys 26.10.01 (64bit)" (put back whenever E-Sys sets its own title again), so it is told apart from an E-Sys started by E-Sys.bat.

**v0.9.1:** E-Sys's vehicle order (FA) tree shows long option titles in full (and as a tooltip). Right-click SALAPA-Element, HO-Wort or E-Wort for "add / remove": every code of that list from ESYS_OpenLauncher_Free's tables, the FA's own ticked, with search and "only for this type key / series"; Apply checks the choice against the tables and puts that list into E-Sys's FA (E-Sys marks it changed; save or write it in E-Sys as usual). The item is greyed out on other nodes. Titles are in English (the tables have no other language).

**v0.9.2:** The launcher's taskbar button (and Alt+Tab) shows the ESYS_OpenLauncher_Free icon instead of Python's: the window gets the icon itself (Tk only set its window class's icon).

**v0.9.3:** Start E-Sys closes the launcher at once. An E-Sys started by the launcher shows the launcher icon and its own start screen (from the very first start: a still picture ships in assets); E-Sys started on its own keeps its icon and splash. New launcher start screen and rounded buttons that follow the theme.

**v0.9.4:** The E-Sys start screen (when started by the launcher) reads "Copyright(C) ESYS_OpenLauncher_Free, powered by Edward".

**v0.9.5:** The E-Sys tools (Compare NCD, FA Helper, DTC, tool names, the FA tree right-click item) follow the launcher language and change with it live. Option titles in 7 languages in the FA Helper and the Options window (which has its own title language). The FA tree shows titles for HO-Wort and E-Wort codes too; the FA tree and Vehicle Profile stay English.

**v0.9.6:** New blue look: blue theme (the new default) and blue icon; the launcher and E-Sys start screens in a new design. Home shows the launch options as switch cards. Settings is grouped into sections with a section list, saves every change at once, and no longer has the main series and reference vehicle fields. The offline setup program is one page and, on a PC where the launcher is installed, offers Reinstall / Update and Remove; its Programs and Features entry shows install date and size. The Storage Info filter box is also in E-Sys 22.06 to 25.10 and 3.40.

**v0.9.7:** Fixed the launcher closing when its window was dragged (right after a tooltip showed). Home is simpler: no series tag or play symbols, and the definitions update row is gone (the header's download icon checks and updates them; their installed date is at the bottom of the Launcher card). Settings has the Home look: an E-Sys card with the version, folder tiles, theme and chassis lookup side by side, and the advanced options as switch cards.

**v0.9.8:** The FDL editor's Filter now has the Storage Info check box in older E-Sys versions too (3.40 and 22.06 to 25.10; it was skipped there). Open Connection writes "// Series = F01, ..." after each target.

**v0.9.9:** Older E-Sys (3.40, 22.06, 24.06) get every launcher feature: the ESYS_OpenLauncher_Free tools section, the Cheat Sheet window, the FA tree's right-click Options, FA Helper and FA/SVT backup (they now find the open FA), and SVT Load opens files saved by newer E-Sys versions, also without a vehicle. Home's Launch options start open and remember whether you closed them. The update notice reads "Update available." with "Available:" on its own line.

**v0.9.10:** Every E-Sys version the launcher supports (3.x, 22.x, 24.x, 25.x, 26.x) counts as tested: Cheat Sheet and FA Apply work on all of them without "Try anyway". Home's Additional tools card lists FDL Cheat Address too.

**v0.9.11:** Setup and updates use one dark window in the launcher's blue look: a header card with a blue top line, the installed and new version and the percentage, a thin progress bar, a dark log, and green when done or red when it failed. Its texts no longer mention GitHub. The E-Sys color theme now works on E-Sys 3.x, 22.x and 24.x too: they have no FlatLaf of their own, so the launcher ships FlatLaf 3.5.2 (`lib\flatlaf`, Apache 2.0) and adds it when it starts them (the offline EXE includes it). The README has new screenshots of the launcher, setup, the start screen, the Cheat Sheet, FA options and Open Connection.

**v0.9.12:** Update launcher (and Try the preview / Back to stable) asks in the launcher's own window: no title bar, the blue top line, "Install the new version?", the installed and the new version as badges (the version number at a commit, not the commit code), the install folder, what is kept, and Later / Update. GitHub is gone from the launcher's texts: the Launcher card no longer lists the commit it would install, the status line shows the version number, and update errors say "update server". The window's height follows the page: it fits Home or Settings when the page opens and when a card gets taller or shorter, up to the screen's height; a size set by dragging the window's edge is kept until another page opens. The scrollbar keeps its place while hidden, so a page that just fits no longer shows and hides it in a loop (the page jumped up and down).
