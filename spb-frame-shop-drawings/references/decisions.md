# Kayle's calls on Debach, v14 to the editor's version 18 (11-19 and 11-20-26)

Each line is a choice Kayle made or approved, and where it lives in the scripts. They carry to the next job
unless Kayle says otherwise. The v1 to v14 calls are in SKILL.md under "The standard".

## The drawings

- **Draw from the model.** Kayle, 11-19: "i thought you were always using the model". Every part is drawn
  from its own geometry in the IFC; anything worked out (screws by rule, typical details) is said to be so.
  `audit_points.py` checks post, rod, washer, peg and plug centres against the model.
  - Stub tenons are centred from the stub's own bottom face (`eng_debach_k` STUB_C), width from the model (STUB_W).
  - Timberlinx (TL B175) drawn full length and at its model width.
  - The scarf key is read from the model's gap (`scarf_gaps`).
  - Leader dots land inside the timber (a representative point when the centroid falls outside).
- **Names on the timber** (Kayle picked option 1): a seen timber gets its name along itself with white behind
  whenever the words fit inside it, even over lines (`ep_draw.ALONG_OVER_LINES = True`). Cut timbers keep callouts.
  Labels within 3 degrees of level or plumb snap to it.
- **Braces named once** per section as "4X8 BRACE TYP.", on the brace farthest from a dimension string.
- **Rods: 3/4" heavy hex** on the drawings (Kayle 11-19 15:51). The Debach model had 8 rods at 5/8"; Kayle fixes
  those in cadwork. Ask on the next job whether the model's rods are right.
- **Ridge into king post: no screws** (Kayle 11-20: "delete the screws on TF10"). `kfix.ridge_kp_screws` stays
  turned off in `eng_debach_k` and `eng_lists_debach_k`.
- **J3** reads as a 2" x 4" tenon (`kfix.j3_tenon`); **plate 86's mortise** past the tenon end is filled
  (`kfix.fill_mortise`) until the model is changed. Both are Debach's; check the next model rather than copy them.
- **J11 / J49** read "opposing birdsmouthed rafters".
- **Wall band on TF2:** `eng_plans_debach_k.wall_band` draws the S-3.2 wall (8 5/8") outside the frame, with the
  note from project.json's `wall_note`.
- **Mudroom** (not in the model) drawn from the Slick set S-1.1/S-2.0 and Kayle's "brackets against sheathing".
- **Porch frame heights** measured from T.O. deck framing (bottom of the HDPE base, z 9.5 on Debach).
- **Interior post base (TF12):** (2) TBS 8 x 240 drawn as real screws, no height dims, a screw profile;
  2 per interior post in the hardware list. Screw choice still to confirm.
- **Scarf screws:** 8 TBS from the top in pairs, 8 x 200 and 8 x 220 (the lower blade is only thick enough near
  the key). Neither length is stocked: flagged.
- **Gable lookouts:** the plug screws into the lookouts are drawn; callout (2) TBS 240.
- **Bracket at the wall:** washer and nut recessed 1 3/8" in a 3 1/2" pocket (to confirm); tenons dashed from the
  model sections; callouts reuse the section texts.
- **Entry porch front elevation** is detail 6 on TF17 (no new sheet).
- **Tenons 3" and change are 4"** (v14 rule, still in force). Kayle lengthens them in the model.

## The Drawing Editor (one link for every job)

https://claude.ai/artifact/PcxPeDHfkfkSHVmeXP7v6F. Kayle edits the drawings there; the PDF build applies the edits.
Kayle on scope, 11-19: "This is perfect. KISS". It is for finishing and marking up drawings, not for drawing
timbers; no settings dialogs; not another Bluebeam.

- **How edits work.** `kanno.py` tags every text and leader the drawing scripts make and saves them as
  `<view>.ann.json`. `kbuild13` gives each one a stable id `<sheet>/<view>/<WORDS>#n`. Kayle's edits are docs in the
  job's collection (Debach: `edits`; doc id = the edit id with `/` as `~` and `#` as `@`; the body has the real id).
  `annorender.py` applies them when the PDF is built (`KEDITS=edits.json`).
- **What Kayle can do** (by version):
  - v2: Dimension (strings, snaps), Pitch, Cloud (a note to Claude that never prints), Send to Claude.
  - v3: right-click finishes points; wheel drag pans.
  - v5: all 20 sheets; "Change on every sheet" for typical notes; edits survive a model change (`reattach.py`;
    any that can't find their place show under "Changes that lost their place").
  - v6: copy and paste, arrows between sheets. v7: White behind, per item and per sheet.
  - v10: Talk (dictation). v11: Screw tool (S) with a live TBS tally on TF20.
  - v13: Hardware tool (H) from Kayle's cadwork library (`hw.json`, built by `hwlib.py` from USERP.SDB, opened
    read-only); Rod set tool (A); Guides (G). v14: countersinks and wrench pockets on rod sets.
  - v15: Save PDF button (jsPDF + svg2pdf, every sheet at 24x36). v16: one editor for every job (jobs.json).
  - v17: the professional look and tools: multi-select, align, duplicate, right-click menu, Measure (M),
    find and replace, show/hide kinds, shortcuts sheet (?).
  - v18: PDF redlining (Add PDF, scale per page, Save redlined PDF merged with pdf-lib) and markup tools (B):
    line, arrow, box, circle, cloud, pen, highlight, stamp; red on PDFs, ink on sheets.
- **Clouds are Kayle's notes to Claude.** To act on them: list the collection, `edits_collect.py`, `clouds.py`;
  fix; then set the cloud's `status` to `done` with a `reply`. Any write to the store needs Kayle's approval
  card; never build a way around it.
- **Checks** run in jsdom with a fake store (`editor/tests/`), never in Kayle's live store.
