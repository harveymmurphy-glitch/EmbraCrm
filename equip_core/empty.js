// SPDX-License-Identifier: MIT
// The CRM keeps what was typed into the form for a new record, saved or not, and shows it in the next one. One client's
// name, number and notes would slip into the record of another. So the form is emptied whenever it closes.
class CRMRecord {
	async onLoad() {
		// For new records this runs once, when the first form opens.
		if (!this.doc.__newDocument) return
		const { fields } = await this.getMeta('CRM Record')
		const isOpen = () => Boolean(window.document.querySelector('[role=dialog]'))
		let wasOpen = isOpen()
		new MutationObserver(() => {
			if (wasOpen && !isOpen()) for (const { fieldname } of fields) this.doc[fieldname] = undefined
			wasOpen = isOpen()
		}).observe(window.document.body, { childList: true })
	}
}
