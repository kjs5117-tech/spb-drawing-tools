# SP&B frame shop drawing tools

Settlement Post & Beam's tools for making a timber frame engineering and shop drawing set from a cadwork IFC model,
to the standard set on the Debach Cottage job (November 2026).

What's here:

- **`scripts/`** the build scripts that turn a cadwork IFC into the 24x36 drawing set, plus the Drawing Editor's helpers.
- **`eng/`** the model reader, joint finder, screw placer and section drawing, with their fonts and logos.
- **`assets/`** the drawing fonts, the SP&B and Slick logos, Debach's title block facts as an example, and the
  cadwork hardware favourites.
- **`editor/`** the Drawing Editor (`index.html` is the whole editor in one file), the hardware library, the job
  list, and its tests.
- **`references/decisions.md`** every drawing choice made with Kayle on Debach, and where each one lives in the scripts.
- **`SKILL.md`** the full instructions: setting up, what to agree before drawing, how to build a set, and how to use
  the editor.

## Using it in Claude Code

1. Clone this repository (or open it if your session already has it):
   `git clone https://github.com/kjs5117-tech/spb-drawing-tools`
2. Ask Claude to read `SKILL.md` and follow it. The repository's root is the skill folder that `SKILL.md` talks about.

## Keeping it safe

This repository is the main copy. When a script, the editor or `SKILL.md` changes, commit it here, then refresh the
backup zip in Google Drive ("SP&B Drawing Tools" folder) and in the debach-cabin channel, so all three match.
GitHub keeps every version, so a bad change can always be undone.
