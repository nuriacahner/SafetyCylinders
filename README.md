# Safety Cylinders (SafetyCylinders)

A Fusion 360 add-in that makes one **solid safety cylinder per tagged trajectory line**, all
at once: on the line's axis, exactly its length, with a diameter of **the original screw or
K-wire diameter × a factor**. Each one is named after its tag (`S1 (seg.)`, `K1 (seg.)`, …)
and gets an appearance of your choice.

Safety cylinders mark the zone round each screw and K-wire that a guide or plate base
must cover. A common rule, and the default here: **3 × the screw diameter** and
**2.5 × the K-wire diameter** (2.4 mm → 7.2 mm, 1.92 mm → 4.8 mm). They can then be used
as the *Safety cylinders* of a guide-base tool.

## Why

Made by hand, every safety cylinder is a separate command: pick the line, type the
diameter and length, rename the body, set its appearance. With a dozen screws and K-wires
that is slow and easy to get wrong. This add-in reads the lines' tags and does all of
them in one step.

## Using it

**PSI tab → Implant panel → Safety Cylinders**

The button is in the **PSI** toolbar tab of the Design workspace, not in the Solid tab. The
add-in creates the PSI tab if it isn't there yet, and shares it with the other add-ins of
the suite. Only if the tab can't be created does the button go to **Solid → Create**
instead.

1. Open it. By default it uses **every tagged trajectory line** in the design. To make only
   some, pick them in **Lines (optional)**.
2. Type the **Screw diameter** and the **K-wire diameter**. They start at 0 every time and
   are never remembered, so the original sizes are always entered on purpose. The K-wire
   diameter is only needed if there are K-wire lines.
3. Check the **Screw factor** (default 3.0) and **K-wire factor** (default 2.5).
4. Optionally change the **Name suffix** (default ` (seg.)`) and the **Appearance**
   (default *Tornillos*).
5. The report shows the resulting diameters and every cylinder that will be made. Press
   **Create cylinders**. It stays disabled until the needed diameters are entered.

| | |
|---|---|
| **Lines** | sketch lines tagged with `traj_id` and `role` (attribute group `OsteotomyPlanner`), as the *Osteotomy Planner* or *Trajectories From Cylinders* tag them |
| **Diameter** | original diameter × factor, per role |
| **Length and position** | the line itself, end to end |
| **Name** | the tag + the suffix: `S1 (seg.)`, `K2 (seg.)` |
| **Appearance** | the design's own appearance of that name, else copied in from **My Appearances**, else from any other library. Not found: Fusion's default, and the report says so. Empty: Fusion's default |
| **Timeline** | one Base Feature per cylinder, named like it, **not grouped**, so you can group them as you like |

OK is refused when a body with one of the new names already exists, so you get one set
of safety cylinders, or when the same ID is on two lines (pick one sketch's lines).

## Install

1. Clone or copy this folder anywhere.
2. Run `powershell -File install.ps1`. It copies the add-in to
   `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\SafetyCylinders`.
3. In Fusion: **Utilities → ADD-INS → Scripts and Add-Ins → Add-Ins**, select
   **SafetyCylinders**, keep *Run on Startup* ticked, and press **Run**.
4. The button appears in the **PSI** toolbar tab, **Implant** panel (next to the Solid,
   Surface, Mesh… tabs at the top).

No extra Python packages are needed.

## How it works

1. The tagged lines are read: every one in the design, or the picked ones. Tags whose line
   was deleted are skipped.
2. For each line, a solid cylinder is made between its two end points with
   `TemporaryBRepManager.createCylinderOrCone`, and added through its own **Base Feature**
   (in a direct design, straight into the body list). It is the same construction as an
   interactive *cylinder from an axis* tool, so the result is the same as making them one
   by one.
3. The body and its Base Feature are named after the tag. The appearance is set.
4. Each body keeps an attribute (`SafetyCylinders` / `spec`) with what it was made from:
   tag, role, diameter, original diameter, factor, length, date and version.

## Repository layout

| Path | |
|---|---|
| `SafetyCylinders.py` | add-in shell: lifecycle, toolbar button, events |
| `sc_core.py` | the dialog, the appearance and building the cylinders; re-imported on every command |
| `sc_plan.py` | the plan, pure Python (no Fusion): diameters, names, order, checks |
| `psi_tab.py` | the PSI toolbar tab shared by the add-ins of the suite (identical copy) |
| `install.ps1` | copies the add-in into Fusion's AddIns folder |
| `resources/SafetyCylinders_v2/` | toolbar icons (a new folder name whenever the icons change: Fusion caches button images by folder for the whole session) |
| `tools/make_icons.py` | draws the icons |
| `tests/test_plan.py` | offline tests of `sc_plan.py` |

## Tests

Offline: `python tests/test_plan.py` (Python 3, no Fusion). It covers the 3 × / 2.5 × rule,
names and their order, diameters by role, the required diameters and factors, repeated IDs
and names that already exist.

Inside Fusion, in throwaway documents, on 12 tagged lines of a distal radius case (9 screws,
3 K-wires):
- all 12 equal to safety cylinders made by hand one by one: diameter 7.2000 / 4.8000 mm,
  the same length, ends within 0.00004 mm; 12 Base Features, no group;
- a second run refused, with nothing made;
- the dialog: invalid with the diameters at 0; with 2 lines picked and the K-wire factor
  set to 3, only those 2 made, the K-wire at 5.76 mm;
- the appearance copied in from My Appearances into a design without it; a missing name
  falling back to the default.

## Known limits

- **The cylinders are not linked to the lines.** Moving a line later doesn't move its
  cylinder; delete the cylinders and run the add-in again.
- **One set per suffix.** Existing bodies with the same names block a new run: delete or
  rename them, or use another suffix.
- **The default appearance name is *Tornillos*.** If your design and libraries don't have
  it, type another name or leave the field empty.

## Licence

MIT. See `LICENSE`.
