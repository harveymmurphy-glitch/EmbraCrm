# equip_core

CRM and ERP for equipment companies, built as one app on Frappe 16, ERPNext 16 and India Compliance 16.

New here, person or AI? Read AGENTS.md, then PROGRESS.md.

## Start

You need git and Docker with 6 GB of memory. On Windows, work inside WSL 2.

    dev/setup.sh     build and start everything; safe to run again
    dev/test.sh      run the tests; dev/test_setup.sh tests the set-up itself
    dev/lint.sh      run the linters

Open http://dev.localhost:8000 and sign in as Administrator with the password admin.
