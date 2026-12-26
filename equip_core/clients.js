// SPDX-License-Identifier: MIT
// Asks before the CRM's form saves a new deal. The server has the same rules, but the form shows its answers at the
// very end, where nobody looks.
class CRMDeal {
	async onBeforeCreate() {
		const { doc } = this
		doc.somebody_else = 0
		if (doc.organization && doc.organization_name && !this.same(doc.organization, doc.organization_name)) {
			// The form hides what was chosen or typed first, and would send both.
			const title = __('{0} is chosen from the list, and {1} is typed', [doc.organization, doc.organization_name])
			const [chosen, typed] = [__('The chosen one'), __('The typed one')]
			if ((await this.ask(title, __('Which one is it?'), [chosen, typed])) === chosen) doc.organization_name = null
			else doc.organization = null
		}
		const { fields } = await this.getMeta('CRM Deal')
		const deal = Object.fromEntries(fields.map(({ fieldname }) => [fieldname, doc[fieldname]]))
		let files
		try {
			files = await this.call('equip_core.clients.question', { doc: deal })
		} catch (error) {
			this.throwError(error.messages?.join('\n') || error.message)
		}
		const [same, other] = [__('Same person'), __('Somebody else')]
		for (const file of files) {
			const title = __('{0} is in your files already', [file])
			if ((await this.ask(title, __('Is it the same person?'), [same, other])) === same) {
				doc.organization = doc.organization_name = file
				return
			}
			doc.somebody_else = 1
		}
	}

	same(one, other) {
		return one.trim().toLowerCase() === other.trim().toLowerCase()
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
