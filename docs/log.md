# Log

Only add to this file. Decisions carry their reason. Each session adds up to three lines.

## Decisions

- 2026-12-25 The prompt (AGENTS.md) wins over the blueprint where they disagree. So far: (a) the engine's own screens come first, where the blueprint says "your own web and mobile screens"; (b) the lawyer's licence check waits under WAITING ON ME instead of blocking the start.
- 2026-12-25 The blueprint is stored as Markdown made from the PDF's own tagged structure, so tables and links survived. The four pictures are transcribed and marked as such.
- 2026-12-25 T01: the engine is baked into one local Docker image from the official `frappe/bench` image, instead of a bench folder in a volume. Reason: an interrupted install restarts cleanly, a changed pin rebuilds, and the production image can come from the same recipe.
- 2026-12-25 T01: `app_license` says gpl-3.0, because the server app extends GPLv3 code. The lawyer confirms before the first customer.
- 2026-12-25 T02 is split. T02a: commands to create, back up, restore and prove one company. T02b: schedule, outside monitoring, production recipe, runbook.
- 2026-12-25 T02a uses restic (BSD-2) and about 190 lines of our own. Options 2 to 5 fall short: Frappe 16 dropped its outside-storage backup, its restore leaves `encryption_key` out and overwrites the live database, and a failed `new-site` leaves half a company behind.
- 2026-12-25 T02a: no "restore under another name". A second copy of a live company could send webhooks, e-invoices and messages, and the blueprint doesn't ask for it.

## Sessions

- 2026-12-25 Session 1: repository started, blueprint and prompt saved, 67 tasks numbered.
