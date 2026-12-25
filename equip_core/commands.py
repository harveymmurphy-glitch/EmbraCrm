"""The operator's commands. The work is in company.py, which is loaded only when a command runs."""

import click


@click.command("create-company")
@click.argument("site")
@click.option("--name", "company_name", required=True, help="The company's legal name")
@click.option("--gstin", help="Its GST number")
def create_company(site, company_name, gstin):
	"""Make a new customer company, for example: create-company abc.example.in --name "ABC Pumps Pvt Ltd" """
	from equip_core import company

	company.create(site, company_name, gstin)


@click.command("backup-company")
@click.argument("sites", nargs=-1)
@click.option("--all", "every", is_flag=True, help="Every company on this server")
def backup_company(sites, every):
	"""Take an encrypted snapshot of a company's database, files and settings."""
	from equip_core import company

	failed = []
	for site in company.companies() if every else sites:
		try:
			company.backup(site)
		except Exception as error:
			click.echo(f"{site}: {error}", err=True)
			failed.append(site)
	if failed:
		raise click.ClickException(f"No backup of {', '.join(failed)}")


@click.command("restore-company")
@click.argument("site")
@click.option("--snapshot", default="latest", help="Its id. The last one if you leave this out")
@click.option("--replace", is_flag=True, help="Put it in place of the company that is there now")
@click.option("--accept-damage", is_flag=True, help="Go on when the backup fails a check")
def restore_company(site, snapshot, replace, accept_damage):
	"""Bring a company back from a snapshot. What it replaces is kept in sites/replaced."""
	from equip_core import company

	company.restore(site, snapshot, replace, accept_damage)


@click.command("prove-restore")
@click.argument("site")
def prove_restore(site):
	"""Check that a company's last snapshot can be restored, without touching the live company."""
	from equip_core import company

	company.prove(site)


commands = [create_company, backup_company, restore_company, prove_restore]
