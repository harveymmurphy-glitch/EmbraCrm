#!/usr/bin/env python3
"""Walks through the CRM in a real browser, for what the other tests can't see: what the form for a new record asks, sends
and forgets. That rests on how the CRM's pages are built, so run it after every update of the engine. It uses the
company that dev/test.sh leaves behind, and needs `pip install playwright` and Google Chrome.

    python3 dev/walk.py"""

import json
import random
import re
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

HOST = "care.test.localhost"
ADDRESS = f"http://{HOST}:8000"
WHO = ("ann@example.com", "Gusher-42-pump")
TAG = "".join(random.choices("bcdfgklmnprst", k=5)).title()


def number():
	return f"+1 312 555 {random.randrange(1000, 9999)}"


def check(what, found, expected):
	assert found == expected, f"{what}: {found}, not {expected}"
	print("ok", what)


class Walk:
	def __init__(self, page):
		self.page, self.sent, self.servers = page, [], set()
		page.on("request", self.note)
		page.on("response", lambda answer: self.servers.add(urlparse(answer.url).hostname))
		page.goto(f"{ADDRESS}/login")
		page.fill("#login_email", WHO[0])
		page.fill("#login_password", WHO[1])
		page.press("#login_password", "Enter")
		page.wait_for_url("**/crm**")

	def note(self, request):
		if "crm_deal.create_deal" in request.url:
			deal = json.loads(request.post_data)["doc"]
			self.sent.append([deal.get("organization"), deal.get("organization_name")])

	@property
	def form(self):
		return self.page.get_by_role("dialog").last

	def wait(self, seconds=1.5):
		self.page.wait_for_timeout(seconds * 1000)

	def open(self, page=None):
		"""Opens the form for a new record, on another page or on this one without loading it again."""
		if page:
			self.page.goto(f"{ADDRESS}/crm/{page}")
			self.wait(3)
		self.page.get_by_role("button", name="Create").first.click()
		self.wait()

	def fill(self, **fields):
		for label, text in fields.items():
			self.form.get_by_placeholder(re.compile(label.replace("_", " "), re.I)).first.fill(text)

	def held(self):
		"""Every word on the form and in its fields, so a missing default shows as well."""
		boxes = self.form.locator(
			"input:visible:not([type=checkbox]), textarea:visible, [contenteditable=true]"
		).all()
		return self.form.inner_text().split() + [
			box.evaluate("(box) => box.value ?? box.innerText") for box in boxes
		]

	def switch(self):
		self.form.get_by_role("switch").first.click()
		self.wait(0.5)

	def choose(self, client):
		self.form.get_by_text("Organization", exact=True).last.click()
		self.wait(1)
		self.page.keyboard.type(client)
		self.wait(1)
		self.page.get_by_role("option", name=client).first.click()
		self.wait(0.5)

	def save(self, *answers, twice=False):
		button = self.form.get_by_role("button", name="Create", exact=True).last
		button.dblclick() if twice else button.click()
		self.wait()
		for answer in answers:
			self.page.get_by_role("button", name=answer).last.click()
			self.wait()
		self.wait(2)

	def slow_down(self, on=True):
		line = {"offline": False, "latency": 100, "downloadThroughput": 500_000, "uploadThroughput": 100_000}
		fast = {"offline": False, "latency": 0, "downloadThroughput": -1, "uploadThroughput": -1}
		self.page.context.new_cdp_session(self.page).send(
			"Network.emulateNetworkConditions", line if on else fast
		)

	def type_everywhere(self):
		for box in self.form.locator("input:visible:not([type=checkbox]), textarea:visible").all()[:4]:
			if box.is_editable():
				box.fill("Secret")

	def click_beside(self):
		self.page.mouse.click(5, 400)
		self.wait(0.5)
		return self.held()

	def close(self):
		"""The CRM's form for notes only closes with its cross."""
		self.page.keyboard.press("Escape")
		self.wait(0.5)
		if self.page.get_by_role("dialog").count():
			self.form.get_by_role("button", name="Close").first.click()
		self.wait()
		assert not self.page.get_by_role("dialog").count(), "the form is still open"


def main():
	with sync_playwright() as playwright:
		browser = playwright.chromium.launch(channel="chrome", args=["--no-sandbox"])
		walk = Walk(browser.new_page(viewport={"width": 1366, "height": 760}))
		firm, person = f"Dock {TAG}", {"first_name": "Mary", "last_name": TAG}

		fresh = {}
		for page in ("deals", "leads", "organizations", "contacts", "tasks", "notes", "call-logs"):
			walk.open(page)
			fresh[page] = walk.held()
			walk.type_everywhere()
			if page != "contacts":  # the CRM empties that one itself
				check(
					f"{page}: a click beside the form doesn't close it", "Secret" in walk.click_beside(), True
				)
			walk.close()
			walk.open()
			check(f"{page}: the form after one that was given up is like new", walk.held(), fresh[page])

		walk.slow_down()
		walk.open("deals")
		walk.type_everywhere()
		walk.close()
		walk.open()
		check("deals on a slow line: the same", walk.held(), fresh["deals"])
		walk.slow_down(False)

		walk.open("deals")
		walk.fill(first_name="Lee", mobile=number(), organization_name=firm)
		walk.save(twice=True)
		check("two clicks make one deal", walk.sent, [[None, firm]])
		walk.page.get_by_role("link", name="Deals").first.click()
		walk.wait(3)
		walk.open()
		check("the form after a deal is like new", walk.held(), fresh["deals"])

		walk.switch()
		walk.choose(firm)
		walk.switch()
		walk.fill(**person, mobile=number())
		walk.save()
		check("a client who was chosen and hidden again isn't sent", walk.sent[1:], [[None, None]])
		walk.open("deals")
		walk.fill(first_name="Kim", mobile=number(), organization_name="Typed first")
		walk.switch()
		walk.choose(firm)
		walk.save()
		check("a client who was typed and hidden isn't sent", walk.sent[2:], [[firm, None]])

		name = f"Mary {TAG}"
		walk.open("deals")
		walk.fill(**person, mobile=number())
		walk.save("Same person")
		check("the form asks, and the same person keeps her file", walk.sent[3:], [[name, name]])
		walk.open("deals")
		walk.fill(**person, mobile=number())
		walk.save("Somebody else")
		check("somebody else gets another file", walk.page.title(), f"{name} (2)")
		check("nothing came from another server", walk.servers - {None}, {HOST})
		browser.close()


if __name__ == "__main__":
	main()
