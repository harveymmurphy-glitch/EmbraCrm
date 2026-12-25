# T02a: what the auditors found, one line each

Every finding is fixed. After the arrow: the step of `equip_core/tests/test_company.py` that notices it now.

**Round 1, on 1752734.** Lean code: approved. Spec: rejected with 8 findings; their report was not kept, so they stand here as the changes they led to.

- Spec: the backup key was handed over in the environment → a file now, `dev/compose.yaml`. The tests did not notice: a fixed Administrator password → 0; a refusal for another reason than the one meant → 3; a wrong chart of accounts → 1; queued jobs that never ran → 1; a lost company setting → 3; a proof that changes the live company → 5; secrets in the arguments of a process → 5.
- Security 1: a company that ticks the engine's own backup encryption stopped every backup → 2.
- Security 2: the copy made by a restore could be read over the web → 5.
- Security 3: a company's administrator could write the version label of a snapshot → 3.
- Breaker 1: the same fault as one of the findings above, already fixed when the report came.
- Breaker 2: a legal name that the engine ignores or changes left a company without books → 1.
- Breaker 3: a backup of an unknown name made a folder of that name → 2.
- Breaker 4: one damaged settings file blocked every company → 3 and 5.
- Breaker 5: an error during the swap left the live company locked → 4.
- Breaker 6: a question at the terminal hung the command → 1.
- Breaker 7: the engine dropped records that hold the words `SQL SECURITY DEFINER */` → 3.
- Breaker 8: the date of a proof could not be saved after the cache was emptied → 5.
- Breaker 9: one lost attachment made `--accept-damage` fail → 5.
- Found by my own test: deleting a copy waited for ever on connections that web processes keep open → 5.

**Round 2, on 80c4ca0.** All four rejected.

- Lean 1: a `backup` setting of the company could leave tables out of the snapshot → 2 and 3.
- Security 1: while a copy was rebuilt, the customer's own notifications went out from it → 3 and 4, and `test_operator_has_no_way_out`.
- Spec 1: no test looked whether the database of a copy was deleted → 1, 3 and 5.
- Spec 2: no test noticed locks that hold only inside one container → 2.
- Spec 3: no test noticed a swap that doesn't wait for a running backup, leaves old connections open, or doesn't wait for the web server → 4 and 5.
- Spec 4: the version label was never compared with the company's own record → 2.
- Spec 5: "never a database that another folder names" was tested for the live company only, not for replaced ones → 5.
- Spec 6: no test noticed a failed proof that notes the date, or a lost public file → 5.
- Spec 7: no test noticed the Administrator password on the screen, or the address of the store in an argument → 0 and 5.
- Spec 8: no test saw a `create-company` that ends well with its first backup, a financial year that contains today, or a failed backup that cleans up → 1 and 2.
- Breaker 1: Ctrl-C while the copy's queued jobs ran counted as "done", and the live company was replaced → 4.
- Breaker 2: a disk that fills just before the swap took the live company down → 4.
- Found by `dev/test_setup.sh`: `docker compose down -v` left the backups behind, so a developer who started from nothing could not set up again → `dev/test_setup.sh`.

**Round 3, on b5bd32c.** All four rejected. Each fault once, with who found it.

- Lean 1, Security 2, Breaker 1: after a restore the company's own notifications could stay silent, because the engine's cache still said there were none → 3.
- Spec 4, Security 1, Breaker 2: a fourth kind of sender, `Automation Flow`, was not switched off in a copy → 4, and `test_nothing_new_acts_on_a_saved_record`.
- Security 3: the first record was saved before the senders were off → 4 (they are off before anything else now).
- Security 4: a page written by the customer could hold up every restore of that company, and Ctrl-C didn't end it → 0, 3 and 4.
- Spec 1: Ctrl-C in the middle of the swap could leave the live company locked → 4.
- Spec 2: a lost table that our own checks read ended in a traceback, also with `--accept-damage` → 5.
- Spec 3: no test noticed a restore that empties the queues of all companies, a wrong answer about the web server, or a plain dump left in a restored company → 3 and 4.
- Breaker 3: Ctrl-C after the swap ended with a bare "Aborted!", although the company had been replaced, or was new and without a backup → 0 and 5.
- Also taken from their remarks: a killed copy left its queued jobs behind → 1, 3 and 5; a kill in the last moment of the swap left the copy open under its working name, now it leaves the company closed and the next command opens it → 2; names of 74 to 80 letters failed after the whole build → 1; the label of an app that this engine lacks → 3.

**Round 4, on ab9a357.** Lean code: approved. The other three rejected.

- Security 1, Spec 2: the customer's Assignment Rules still acted in a copy. They could stop every restore of that company and ran in the process that holds the root password. This was the third round in which something of the customer's acted in a copy, so the rule changed: a snapshot of the engine's own versions is loaded without saving a record; only an older one is migrated → 5 (a trap that any saved record would spring).
- Security 2: the words of Breaker 7 (round 1) in the default of a custom field made every later backup of that company useless → 3.
- Spec 1: a lost table went unnoticed when the engine makes it again by itself (`__Auth` while loading, others while migrating); a lost `File` table stopped the restore. Now the dump itself is compared → 5, with the real commands.
- Breaker 1: no test noticed a failed migration or a failed job that is ignored, or jobs started by other jobs → 0, 3 and 4.
- Spec 3: no test noticed jobs left waiting after a create, secrets handed to a process in a copy, "restored and in place" said too late, a lost `pause_scheduler`, a label other than the first, or old settings that are gone → 1, 3, 4 and 5.
- Taken from their remarks: a failure in a copy ends in a sentence, not in a traceback → 4.

**The last audit, on 78d4dd6.** By the owner's terms only lost data, leaked data or a company that goes down blocked. All three rejected: four ways in which something inside one company made its own later backups impossible to restore, `--accept-damage` included. No leak to another company or to the outside was found.

- Breaker 1, Spec 1, Security 1: a form whose table the engine can't make (too wide, or a date field with the default "Tomorrow") keeps its record, and the restore stopped at it. An everyday slip → 5.
- Breaker 2, Spec 2, Security 3: a form with the words "SQL SECURITY DEFINER" in its name → 3.
- Spec 3, Security 2: any user could take the name of the row that holds back emails → 5.
- Security 4: the company's administrator could edit the version record, so every snapshot counted as older and was migrated, with his own rules acting in it. The versions are noted in the settings now → 1 and 3.
- Taken from their lists: a label of an app without a version that this engine lacks → 3; lost tables of number series, sessions and single settings → 5.

Not blocking, still open:

- For T02b: a single record of more than 8 to 16 MB can be backed up but not loaded again (`max_allowed_packet`); any user can make one on purpose. A failed load prints the customer's rows, so mind the logs.
- For T02c: a release of our app without a higher version number would be restored unmigrated. For T34: after installing another app, run `bench migrate`, which notes its version.
- For the runbook: after `--accept-damage` with a lost User Permission table, users see more than they should. Look at the list before letting anybody in.
- A lost number sequence (`create sequence`) isn't noticed. A Property Setter that sorts the File list by a field that is gone stops the proof (administrator, on purpose). A snapshot tag without "=" stops the restore. An older snapshot can still be held up by the customer's own rules, as in any engine update.
- Tests missing: an undamaged snapshot of the engine's own versions going live (done by hand by two auditors: 820 tables equal); the ten-minute limit of the wait for a backup; the trap of step 5 springs for one kind of record only.
- Cache entries of deleted copies stay in the cache server (3 MB after 25 copies).

**The check of those fixes, together with US1, on 9a0e9f9.** One fresh auditor. T02a approved. US1 rejected for one word, an Indian web address in an error message; changed, and found by no search any more. He took nine new behaviours away one at a time, and a test failed for each. Then he brought back a company full of odd forms, names and texts, and one with invoices, payments and cancellations; the books were equal to the cent.

Not blocking, still open:

- **For T04, before a customer gets the role System Manager:** the engine lets that role register any function without arguments as a scheduled job. Shown: one company's administrator emptied the job queue of another company that way (`frappe.utils.doctor.purge_pending_jobs`). He can also make the version note of his own company newer than it is. Accepting only the functions that the apps' hooks name closes both.
- For T02b: a form without a table fails every proof until somebody deletes the form, so the alarm must say so. A lost table of number series or sessions is reported but not made again.
- For T02c: before an engine update, look for own fields on the engine's forms whose default can't be stored; they stop the migration, live and in a copy.
- For T08: the button "Create Tax Template" on the company form brings the invented taxes back. New companies round half to even (6% of 10.75 is 0.64); check what the states want. No default account is set for deferred revenue and for advances, although the chart has them.
- Tests missing, all done by hand: an older snapshot with such a form, the migration of a live company killed half-way, a fiscal year made on New Year's Eve in the company's own time zone.
