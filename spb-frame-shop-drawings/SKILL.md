---
name: "spb-frame-shop-drawings"
description: "Make SP&B's 24x36 timber frame engineering and shop drawing set from a cadwork IFC in the Debach standard, and load it into Kayle's Drawing Editor for edits, clouds, redlines and Save PDF. Use for drawings like Debach, a set to get stamped, the next job's IFC drawn to the same standard, or anything about the Drawing Editor."
---

# SP&B frame drawing set and Drawing Editor (Debach standard, 2026-11-20)

Written from the Debach Cottage set (20 sheets) and the Drawing Editor's version 18. Every choice here was made
with Kayle on Debach, 11-18 to 11-20-26; the later ones, with where each lives in the scripts, are in
`references/decisions.md`. Read it before the first build.

Kayle owns SP&B and is not a developer. Plain English, one step at a time, no code in replies. Spell it
"Timberlinx". No prices anywhere. Never the client's phone, email or home address on a sheet; the site address is fine.

## Getting the files (do this first)

A saved skill keeps only this page, not the folders below. The full set of files (scripts, fonts, logos, editor,
tests, `references/decisions.md`) lives in three places. Use the first one you can reach and call that folder the
skill folder below:

1. **GitHub (the main copy):** Kayle's private repository `kjs5117-tech/spb-drawing-tools`. Its root is the skill
   folder. In Claude Code, use it if the session already has it checked out; otherwise clone it
   (`git clone https://github.com/kjs5117-tech/spb-drawing-tools`). In Claude Duet, use it if the repository is
   attached to the channel.
2. **Google Drive (backup):** `spb-frame-shop-drawings-bundle.zip` in the "SP&B Drawing Tools" folder of Kayle's
   Drive. Download it and unzip it into the working session.
3. **The debach-cabin channel:** `skills/spb-frame-shop-drawings-bundle.zip` (about 1 MB). From another channel, find
   debach-cabin with `list_projects`, read the zip with `read_other_project_file` (it comes back as a file) and unzip it.

If none of these can be reached, stop and tell Kayle in one line; don't rebuild the scripts from memory.

When any script, the editor or this page changes, commit it to the GitHub repository, then rebuild the zip from the
same files and replace both copies: `skills/spb-frame-shop-drawings-bundle.zip` in debach-cabin and the one in the
Drive folder. All three should always hold the same files.

**Everything is in the skill folder.** Nothing is read from the Debach project folder or an old session.
- `scripts/` the set builder (top level) and the editor's helpers. `scripts/spbpaths.py` is the one place paths live.
- `eng/scripts/` the model reader, joint finder, screw placer and section drawing (newer than the copies in
  `spb-engineering-drawings`; don't swap them back). `eng/assets/` its fonts and Fire Tower logo.
- `assets/fonts/` osifont (CAD lettering) and Architects Daughter; `assets/brand/` the SP&B logos;
  `assets/slick_ink.png` Slick's logo; `assets/project-example-debach.json` Debach's title block facts;
  `assets/examples/debach/bracket_sec.json` Debach's bracket section data.
- `editor/` the Drawing Editor (`index.html` is the whole editor in one file), `hw.json` (Kayle's cadwork hardware
  library), `jobs.json`, and `tests/`.

Below, `S` is this skill's `scripts/` folder.

## Setting up (once per computer or session)

- Python 3.10+ with ifcopenshell, trimesh, shapely, scipy, numpy, matplotlib, manifold3d, networkx,
  mapbox_earcut, pypdf, cairosvg, pillow.
- `python3 S/setup_fonts.py` copies the drawing fonts into `~/.fonts`. cairosvg needs them; without them the
  PDF letters come out in the wrong font.
- For the editor's tests: Node with `npm install` in `editor/tests` (jsdom, jspdf, svg2pdf.js, pdfjs-dist, pdf-lib,
  pinned to the versions the editor loads).

## The working folder

Each job gets its own working folder `W` (set `KWORK=W`, or run from inside it). It holds:
- `job/` the job folder made from the IFC (`KJOB` names another);
- `project.json` the title block and cover facts. Copy `assets/project-example-debach.json` and change every value.
  The build stops if it's missing; it never falls back to Debach's;
- `cover.png` the cover render; `engsvg/` the drawn views (`KENG` names another);
- `bracket_sec.json` only if the job has Debach-style porch brackets (copy Debach's as a pattern);
- what the build writes: `review.html`, `sheet_index.json`, `mesh.pkl`, the PDF folder.

## Before you start: what to agree with Kayle

Ask in a few plain lines, and don't draw until these are settled. Never guess a fastener or a size.

- **The model.** The newest IFC export from cadwork, with element attributes on (production numbers). Check its
  export time and say it back ("the 8:20 PM export"). Debach v12 went wrong because it wasn't the newest model.
- **The title strip** (all goes in project.json): project name and site address, owner, designer, builder, engineer of
  record with logo and contact, drawn by (KJS), checked, the issue date and revision 0's description, the model file.
  No license number, no prices, no production or BTL numbers. The engineer's logo goes in `W` (or `assets/`) by
  file name; don't take a logo from the web without asking Kayle.
- **Species and grades,** in Kayle's words, and which cadwork material is exterior (`ext_material`; Debach Material10).
  Debach: interior eastern white pine, fresh sawn, boxed heart, No. 1; exterior Douglas fir, KD19, No. 1 and better, FOHC.
- **Post bases, interior and exterior,** fastener by fastener. Debach: interior posts on a 4" round stub tenon into
  solid LVL blocking, (2) TBS 8 x 240 toed in (to confirm); porch posts into the PSL beam on a Timberlinx (TL B175).
- **Screws:** Rothoblaas TBS 8 mm in 140, 240, 340 and 440 lengths (Debach). One under every oak plug, at least 3"
  into the timber it fastens, shortest stocked length that does it; "length to suit" where none fits (Debach J18).
- **Rods and hardware:** Debach: 3/4" heavy hex, 18-8 stainless, 3" x 3" x 1/4" plate washer and nut each end,
  3 threads past the nut, 1" slot; opposing oak wedges at the plate scarf. Ask whether the model's rods are right.
- **The wall and roof build-ups** from the architect's or engineer's set (Debach: Slick S-3.2, wall 3/4" strapping + 2x8 framing + 5/8" CDX; roof 3/4" T&G + 14" TJI + 5/8" CDX).
  Take them from the set, not from memory. They set screw lengths
  through the sheathing and the grey bands and notes (`wall_note`, `buildup_note` in project.json).
- **The tenon rule.** Kayle, 11-19-26: "tenons that are 3 and change should be spec'd as 4"." Called 4", relish
  grows by the same, and Kayle is told to lengthen them in the model.

Anything not settled is drawn as best known and marked **to confirm** on the sheet, in the callout itself, and listed
in the reply. When Kayle answers, put the answer on the sheet and take the mark off.

## The standard

### The sheet
- **24x36 (ARCH D), landscape,** laid out so the shop's 11x17 half-size print reads; nothing under about 6 pt at
  half size. Foot of the title strip: "Drawn for 24x36. 11x17 prints are half size, not to scale."
  Scales as they read at 24x36: sections 1/2" = 1'-0", post base 3" = 1'-0", rod detail 6" = 1'-0".
- **Title strip down the right edge:** full SP&B logo with the peg holes, company address; project, site, owner,
  designer, builder; engineer with logo and contact; species and grades; revision block; key plan with this sheet's
  line heavy ("This sheet: bent 3"); the stamp square with "Not for construction until stamped"; sheet title,
  scale, date, drawn, checked, model file, sheet number large. Terse: label and value.
- **Cover in colour** (TF1): a colour render from above (never from underneath), the notes and the sheet index.
  Everything else is black on white.

### Lettering
- **CAD single-stroke capitals everywhere,** drawings and title strip: osifont. Kayle: "use CAD font on the titleblock too."
- House text rules (`cad13.words`): capitals; **commas, not middle dots**; **"x" for sizes** (8x10, 8 x 240);
  a whole number and its fraction never split across lines.
- View titles in the drafting manner: the name, a heavy and a light rule under it, the scale below.

### Line work
- Seen edges solid. **Joinery inside the timber dashed.** Screws dashed, heavier, with a bar at the head.
- **Exterior on its own sheets,** the interior frame faint grey, seen lines only. Kayle: "Make the interior stuff faint."
- Wall and roof build-ups in light grey to the face of the sheathing, with a note naming the source sheet. Rafter tails
  butt the sheathing and are screwed from the roof side.

### Callouts
- **Seen timbers named on themselves,** white behind, whenever the words fit (Kayle's pick); cut timbers on a short
  leader. Braces once per section, "4X8 BRACE TYP."
- **Each kind of joint called out once per view,** plain words, "typ." where it repeats:
  "1 1/2" X 4" TENON, 3/4" HOUSING, (2) 1" OAK PEGS, J19 TYP."
- **Close to the joint, short leaders** (Kayle: "shorten them up, look at every callout"). Level or 45 degrees,
  a short shoulder, never across lettering. The build prints each view's longest leaders; fix anything over 1.0.
- Hardware called out where it is (Timberlinx, rods, washers, standoffs, TBS with size). Details by number and sheet.

### Dimensions
- One style everywhere, as drafting software draws them: thin lines, 45 degree ticks, extension lines 1/16" short,
  text centred a set distance off (Kayle: "always centered in the span").
- Strings: outside of frame to post centres, centre to centre, overall. Grid bubbles at the bottom.
- **Heights from the top of the subfloor (0")** up the right as level heads; peak at the top of the king post;
  porch heights from T.O. deck framing. **Pitch on every roof slope.** Brace legs once per kind.

### "To confirm"
Anything the model doesn't settle and Kayle hasn't answered is drawn as best known and marked **"to confirm"** in the
callout itself ("TAPER TO CONFIRM"), never left out and never guessed silently. Engineering calls read "engineer to
confirm" (rod grade). When Kayle answers, put the answer on the sheet and take the mark off. List every open one in the reply.

## The set (Debach, 20 sheets)

| Sheet | What |
|---|---|
| TF1 | Cover: colour model, notes, index, model checks |
| TF2 | Post layout with the post schedule (interior and exterior split) and the wall band |
| TF3, TF4 | Floor framing plan, roof framing plan |
| TF5 to TF8 | Section at each bent |
| TF9 to TF11 | Section at each wall, and at the ridge line |
| TF12 | Interior details (rod, interior post base), shop notes, legend |
| TF13 | Exterior framing plan |
| TF14 | Exterior porch frames |
| TF15, TF16 | Gable overhang, eaves (with build-ups and rafter tails) |
| TF17 | Exterior details (plate scarf, bracket at the wall, porch post on Timberlinx, entry porch elevation) |
| TF18, TF19 | Joinery schedule |
| TF20 | Timber and hardware (with the live count of screws and rod sets added in the editor) |

A new frame has its own bents, walls and exterior pieces; keep the order.

## The pipeline

From the working folder `W`, with `export KLETTER=cad KWORK=W`:

1. **Job folder** from the IFC: in `W/job` holding a copy of the IFC,
   `python3 <skill>/eng/scripts/extract_ifc.py MODEL.ifc` then `python3 <skill>/eng/scripts/survey.py`.
   Gives `els.pkl`, `extras.pkl` (hardware like TL B175), `model.json`, `job.json`. Then
   `python3 S/make_joints.py job` reads every joint from the solids into `job/joints.pkl` (again whenever the IFC changes).
2. **Sections:** `KMODE=int python3 S/eng_debach_k.py job engsvg` (bents and walls), then `KMODE=ext` (porch frames,
   gable, eaves). A view name as a third argument redraws just that one, with a space: `"bent 3"`, `"wall C"`.
3. **Plans:** `KMODE=int python3 S/eng_plans_debach_k.py job engsvg`, the same with `KMODE=ext`, then
   `KMODE=all ... job engsvg posts`.
4. **Lists:** `python3 S/eng_lists_debach_k.py job engsvg/lists.json`.
5. **Cover:** `python3 S/mesh13.py` then `python3 S/render_color13.py 225 28 3600 cover.png 1800` (from above, southwest).
6. **PDF:** `KENG=engsvg KEDITS=edits.json python3 S/pdf13.py OUT` writes `OUT/set.pdf` and a PDF and PNG per sheet.
   `... pdf13.py OUT bent-3,tf12` builds just those (keys: tf1 to tf4, bent-1 to bent-4, wall-B, wall-C, wall-D,
   tf12, tf14 to tf21). Leave `KEDITS` off before the editor has any edits. `python3 S/kbuild13.py` alone writes
   the HTML review page `review.html`.

What the top-level scripts do: `kbuild13.py` lays out every sheet (reusing `build18.py`'s helpers, details from
`details14.py`); `kfield.py` the sheet; `cad13.py` lettering; `dimstyle.py` dimensions and levels; `klevels.py`
heights; `klabels.py` names and callouts; `kctx.py` the faint interior; `kfix.py` Debach's model fixes;
`kanno.py` / `annorender.py` the editor's tags and edits; `plumb_patch.py` a model fix-up the lists use.
Checks: `audit_points.py` (drawn parts against the model), `cmp_models.py` (two exports), `btlparse.py`,
`btlcheck.py`, `btlcmp.py`, `btlassign.py` (against a cadwork BTL; run in a folder holding `btl/`, `joints.csv`
and `missing-mortises.csv`).

### Not yet general (change for the next job)
Settings now: paths, the title strip, species, engineer and logo, cover, revision, model file, cover notes and
build-up notes (project.json). Still Debach's, to reuse as patterns and check against the new model:
- The sheet list, titles and order, the TF13 fold (`SHIFT` renumbers TF14+ down by one), key plan lines and grid
  names in `kbuild13.py` and `pdf13.py`; the view list in `eng_debach_k.py` and `eng_plans_debach_k.py`.
- The fixes in `kfix.py` (J3, plate 86's mortise), the mudroom and wall band, porch deck height, J18 "length to suit".
- The details in `details14.py` and `build18.py` (rod, post base, scarf, bracket from `bracket_sec.json`, Timberlinx).
- `mesh13.py` scales the cover to 16.891 across (the lighting was set at that size); keep it.

## The Drawing Editor

One editor for every job: https://claude.ai/artifact/PcxPeDHfkfkSHVmeXP7v6F. Kayle edits there (retype, move,
delete, add callouts, dimensions, pitch, screws, hardware, rod sets, guides, markups, clouds) and presses Save PDF
or Save redlined PDF. What Kayle can do, version by version, is in `references/decisions.md`.

**Bringing a new job in, to the same link:**
1. Build the job's views (pipeline steps 1 to 4), then pack the sheets:
   `KWORK=W KENG=engsvg python3 S/editpack.py <editor folder>/jobs/<slug> "<Job name>" <sheet keys>`.
2. Read the editor's current `jobs.json` from the published artifact (Artifact read with `path`) and add
   `{"id": "<slug>", "name": "<Job name>", "dir": "jobs/<slug>/", "coll": "edits_<slug>"}`. Debach stays as it is
   (`dir ""`, collection `edits`). The first entry opens first for a new viewer.
3. Publish to the same link with `files` for `jobs.json` and every file under `jobs/<slug>/` (at most 255 files a
   publish). Omit `icon`. Omit `capabilities` to keep them; if one is ever added, pass the whole set:
   `{db:{}, dictation:{}, room:{}, user:{}, downloads:true, assets:{}}`.
4. The job list shows at the top once there are two jobs. Kayle's edits for the job go to `edits_<slug>`.

`editor/index.html` here is version 18 as published. Change the editor by editing that file, test, then publish it
to the same link. Debach's 15 MB of packed sheets are not in this folder; they're on the published editor.

**Printing Kayle's edits:** ArtifactData `list` on the job's collection (with `out_dir`), then
`python3 S/edits_collect.py <that dir>/<collection> edits.json`, then the PDF step with `KEDITS=edits.json`.
After a model change, rebuild and repack, then `python3 S/reattach.py edits.json <editor dir> out.json` matches the
edits to their new ids and lists any that lost their place; the moved ones are written back to the store (new doc,
old one deleted) only through Kayle's approval card, and Kayle is told about the lost ones. `python3 S/clouds.py edits.json` lists Kayle's clouds (notes to Claude): fix each, then
mark it done with a reply. **Any write to the store goes through Kayle's approval card**; never build a way around it.
Reading with `list` is fine.

**Hardware library:** `python3 S/hwlib.py <USERP.SDB> assets/hw-favourites.json editor/hw.json` rebuilds `hw.json`
from Kayle's cadwork library (it opens the SDB read-only). The favourites file lists the library folders to put on top
(Debach: All Thread).

**Tests** (jsdom with a fake store, never Kayle's live store; say so when reporting):
`node feat17.js <editor dir> <edits.json>` (35 checks); `node mk.js` then `node redline18.js <editor dir> <edits.json>`
(PDF redlining, all pass); `node pdfbtn.js <editor dir> <edits.json> <out.pdf>` (Save PDF: Debach gives 20 pages);
`chkhw.js`, `chkax.js` (hardware, rod sets, guides); `jobs.js <editor dir> <edits.json>` (needs a second job `tj`
in jobs.json, with `jobs/tj/`). The editor dir needs the job's `set.json`, `sheets/` and `fonts/` beside `index.html`;
pull them from the published artifact. Use `tests/empty.json` when there are no edits.

## Checking, before Kayle sees it

- Built from the **newest IFC**; counts (posts, braces, rafters, plugs, pegs, TBS) match the model. Say which export.
- Look at every sheet whole, then crop the busy places at high resolution. No label over a line or another label.
- Every tenon of 3" and change reads 4"; no dots in text; "x" everywhere; Timberlinx spelled right.
- Leaders: fix every one over 1.0 or say why it stays.
- Every "to confirm" is real and listed for Kayle; every one Kayle answered is gone.
- Text search the PDF for "to confirm", "TF", and old sheet numbers after any renumbering.
- **Regression (Debach, 11-20-26):** with `W` holding Debach's job folder, `project.json` from the example, the
  cover and `bracket_sec.json`, redrawing bent 3 and the lists and building the set with Kayle's edits gave all 20
  sheets word for word and pixel for pixel the same as the issued build, and `make_joints.py` found the same 357
  joints. Run this again after changing any script.

## Delivering

Save the PDF as `NAME_Frame_Engineering_vN.pdf` beside earlier versions (never overwrite). Republish to the same
artifact links so Kayle keeps one link for the review page and one for the editor. Tell Kayle in a few lines what
changed, what to change in the model, and what is still to confirm.

## Still open on Debach (11-20-26)

- Title strip: Builder and Checked are blank.
- To confirm: interior post base screws, wedge taper, the 1 3/8" nut pocket, scarf screws 8 x 200 and 8 x 220 (not
  stocked), the mudroom face 3 1/8" off Slick's 10'-6".
- For Kayle in cadwork: lengthen the 3" to 4" tenons to 4", the 8 rods at 5/8", plate 86's mortise.
- J18 TBS "length to suit".
