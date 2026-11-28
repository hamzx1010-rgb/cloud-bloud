# Delivery split: GitHub ↔ MEGA

GitHub holds **source code only**. MEGA holds **finished artifacts**. This keeps
large binaries out of GitHub storage.

| What | Where |
| --- | --- |
| Source code, configs, docs, scripts | This repo (GitHub) |
| Finished MP4s, game builds, website builds (`dist/`, `build/`) | `mega:opencode/` |
| Scratch files / work in progress | Local only, `~/cloud/projects/<project>/` |

## How a finished project is delivered

1. Copy the final files into `~/cloud/deliverables/<project>/`.
   The sync daemon mirrors that folder to `mega:opencode/` every 5 minutes.
2. Commit the source into this repo under `<project>/` and push.
   `.gitignore` blocks video, archives, installers and build output from being
   committed by mistake.
3. If a final file is needed for the repo to be useful, commit only a small text
   pointer noting its filename on MEGA — never the binary itself.

## Retention

MEGA is accumulate-only (`rclone copy`). Deleting a file from
`~/cloud/deliverables/` does **not** remove it from MEGA — uploaded files stay
there until deleted from MEGA explicitly.
