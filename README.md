# equip_core

A CRM and an ERP for companies in the United States, each usable alone or both together. One app of our own on Frappe 16, Frappe CRM 16 and ERPNext 16.

New here, person or AI? Read AGENTS.md, then PROGRESS.md.

## Start

You need git and Docker with 6 GB of memory. On Windows, work inside WSL 2.

    dev/setup.sh     build and start everything; safe to run again
    dev/test.sh      run the tests; dev/test_setup.sh tests the set-up itself
    dev/lint.sh      run the linters

Open http://dev.localhost:8000 and sign in as Administrator with the password admin.

## Customer companies

Every customer has a company of its own: one database, its own files, its own encrypted backup store. The operator works in the `ops` container, the only one with the database root password and the backup keys:

    docker compose -f dev/compose.yaml run --rm ops bash

    bench create-company abc.example.com --name "ABC Care LLC" --time-zone America/Chicago --tool crm
    bench add-tool abc.example.com erp                 when it wants the ERP too; its people wait some minutes
    bench backup-company --all
    bench restore-company abc.example.com              when it is lost
    bench restore-company abc.example.com --replace    when it is there but wrong; the old one is kept in sites/replaced
    bench prove-restore abc.example.com                checks the last backup without touching the company

`--tool` is `crm` or `erp`; give it twice for both. `--trade home-care` or `--trade warehouse` fits a new CRM to that trade: its stages, forms, lists and words. `--examples` fills a new company with invented people, to show it to others. Both open at the company's address: people who may use the CRM start there, everybody else in the ERP.

`python3 dev/walk.py` walks through the CRM in a real browser, after `dev/test.sh` and after every update of the engine. It needs `pip install playwright` and Google Chrome.

After a restore all email of that company waits: look at its Email Queue, delete what went out already, then press Resume Sending.
