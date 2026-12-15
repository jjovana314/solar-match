import { beforeEach } from 'vitest'

// jsdom has no <dialog> modal API; a minimal stand-in is enough for component tests.
if (!HTMLDialogElement.prototype.showModal) {
  HTMLDialogElement.prototype.showModal = function (this: HTMLDialogElement) {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function (this: HTMLDialogElement) {
    this.open = false
  }
}

// Each test starts logged out.
beforeEach(() => localStorage.clear())
