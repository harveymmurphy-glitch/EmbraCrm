// SPDX-License-Identifier: MIT
// The CRM keeps what was typed into the form for a new record, saved or not, and shows it in the next one. One client's
// name, number and notes would slip into the record of another. So the form is emptied whenever it closes.
class CRMRecord {
	onLoad() {
		// For new records this runs once, some time after the first form has opened. That one may be closed again.
		if (!this.doc.__newDocument) return
		let wasOpen = true
		const watch = () => {
			const isOpen = Boolean(window.document.querySelector('[role=dialog]'))
			// __v_raw is the plain object with everything that the form holds.
			const held = wasOpen && !isOpen ? Object.keys(this.doc.__v_raw) : []
			for (const field of held) if (!['doctype', '__newDocument'].includes(field)) this.doc[field] = undefined
			wasOpen = isOpen
		}
		watch()
		new MutationObserver(watch).observe(window.document.body, { childList: true })
		// A click beside a form would close it, and the notes of a whole call would be gone.
		const isCreate = (button) => button.innerText.trim() === __('Create')
		const keepOpen = (event) => {
			const forms = [...window.document.querySelectorAll('[role=dialog] button')].filter(isCreate)
			if (forms.length && event.target.matches('.dialog-overlay')) event.stopPropagation()
		}
		window.addEventListener('pointerdown', keepOpen, true)
	}
}
