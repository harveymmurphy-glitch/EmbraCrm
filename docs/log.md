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
- 2026-12-25 T01: Valkey 9.2.2 instead of Redis 8.6. Redis 8 comes only under RSALv2, SSPLv1 or AGPLv3 (https://redis.io/legal/licenses/), which AGENTS.md rules out. Valkey is BSD-3 (https://github.com/valkey-io/valkey/blob/9.2.2/COPYING), and the official Frappe page lists it. Both read 2026-12-25.
- 2026-12-25 T01: while auditing, the auditor dropped the development company `dev.localhost` by mistake. It held one generated test record. `dev/setup.sh` made it again. Since then `dev/test_setup.sh` and every audit clone use their own compose project name, set with COMPOSE_PROJECT_NAME, so they can't reach the development system.
- 2026-12-25 The remote is the public repository EmbraCrm. AGENTS.md asks for a private one; the owner was told and chose public. So nothing private may ever be committed, test data included.
- 2026-12-25 T01 audit round 2: still open were checks that dev/test_setup.sh did not make (a half-made company, the site answering from this computer, a killed build, the certificate under any file name) and one new fault: every clone built the same image name.
- 2026-12-25 Handover test after T01: a fresh agent with only the repository named the right task, the right next action, the last approval and what waits on the owner. It found two gaps in PROGRESS.md, now filled.
- 2026-12-25 T02a came to about 330 lines without blank ones, not 190. What the estimate missed: running the engine's own queued jobs before a company takes its name, giving up on a silent store, clear messages, and the checks before a copy counts as good.
- 2026-12-25 For T05: `sites/replaced/`, its locked databases and the backup stores also hold personal data, so an erasure request must reach them or their deletion date.
- 2026-12-25 T02a audit round 1: the lean-code auditor approved. Rejected by the other three. Spec, 8 findings: tests that would not notice a broken rule, and the backup key handed over in the environment. Security, 3: a company that ticks the engine's own backup encryption stopped every backup, the copy made during a restore could be read over the web, and a company's administrator could write the version label. Breaker, 9: a legal name the engine ignores left a company without books; a backup of an unknown name made a folder; one damaged settings file blocked every company; an error in the swap left the live company locked; a question at the terminal hung the command; the engine dropped records holding certain words; the date of a proof could not be saved after a cache flush; one lost attachment made `--accept-damage` fail. All fixed, each with a test. My own new test found one more: deleting a copy waited for ever on connections that web processes keep open.
- 2026-12-25 For T02b. Settings: `developer_mode` 0, or the engine shows a debugger to visitors; no `admin_password` in common_site_config.json, or every new company gets it; the public router serves neither `_new` names nor `sites/replaced/`. To build: backup every 15 minutes, thinning, one proof per company a month, an outside monitor, a locked copy in a separate account, perhaps one backup key per company. Recipe: the official images and compose file (https://github.com/frappe/frappe_docker, MIT). Runbook: a killed restore is cured by running the same command again; how to undo a replace.

## Sessions

- 2026-12-25 Session 1: repository started, blueprint and prompt saved, 67 tasks numbered.
