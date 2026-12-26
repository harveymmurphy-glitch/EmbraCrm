// SPDX-License-Identifier: MIT
// Asks before the CRM's form saves a new deal. The server has the same rules, but the form shows its answers at the
// very end, where nobody looks.
class CRMDeal {
	async onBeforeCreate() {
		const { doc } = this
		// The form's button stays alive while the server is asked. A second click must not make a second deal.
		if (this.waiting) throw new Error('One click is enough')
		doc.somebody_else = 0
		// The form hides whom somebody chose or typed before turning the switch, and would send both.
		const label = [...window.document.querySelectorAll('[role=dialog] div')].find(
			(one) => !one.children.length && one.textContent.trim() === __('Choose Existing Organization'),
		)
		const known = label?.parentElement.querySelector('[role=switch]')?.getAttribute('aria-checked')
		if (known) doc[known === 'true' ? 'organization_name' : 'organization'] = null
		const [same, other] = [__('Same person'), __('Somebody else')]
		for (const file of await this.files()) {
			const title = __('{0} is in your files already', [file])
			if ((await this.ask(title, __('Is it the same person?'), [same, other])) === same) {
				doc.organization = doc.organization_name = file
				return
			}
			doc.somebody_else = 1
			if (doc.organization) {
				doc.organization = null
				this.throwError(__('Who is the client?'))
			}
		}
	}

	async files() {
		this.waiting = true
		try {
			const { fields } = await this.getMeta('CRM Deal')
			const doc = Object.fromEntries(fields.map(({ fieldname }) => [fieldname, this.doc[fieldname]]))
			return await this.call('equip_core.clients.question', { doc })
		} catch (error) {
			this.throwError(error.messages?.join('\n') || error.message)
		} finally {
			this.waiting = false
		}
	}

	ask(title, message, answers) {
		return new Promise((resolve) =>
			this.createDialog({
				title,
				message,
				actions: answers.map((label) => ({
					label,
					onClick: (close) => {
						close()
						resolve(label)
					},
				})),
			}),
		)
	}
}
