<script setup lang="ts">
import { onBeforeUnmount, ref, useId, watch } from 'vue'

/**
 * Modal built on the native <dialog>: focus is moved into it and restored afterwards,
 * the page behind is inert, and Esc closes it. Closing is blocked while `busy`.
 */
const props = defineProps<{ open: boolean; title: string; busy?: boolean }>()
const emit = defineEmits<{ close: [] }>()

const el = ref<HTMLDialogElement | null>(null)
const titleId = useId()

watch(
  [() => props.open, el],
  ([open, dialog]) => {
    if (!dialog) return
    if (open && !dialog.open) dialog.showModal()
    if (!open && dialog.open) dialog.close()
  },
  // 'post': open only after the slot content has rendered, so autofocus finds its target.
  { immediate: true, flush: 'post' },
)

onBeforeUnmount(() => el.value?.close())

function requestClose() {
  if (!props.busy) emit('close')
}

function onCancel(event: Event) {
  // Esc: let the parent decide (it owns `open`).
  event.preventDefault()
  requestClose()
}

function onBackdropClick(event: MouseEvent) {
  // Clicks on the ::backdrop land on the <dialog> element itself.
  if (event.target === el.value) requestClose()
}
</script>

<template>
  <dialog
    ref="el"
    class="dialog"
    :aria-labelledby="titleId"
    @cancel="onCancel"
    @click="onBackdropClick"
  >
    <div class="dialog-panel">
      <header class="dialog-header">
        <h2 :id="titleId">{{ title }}</h2>
        <button
          type="button"
          class="close"
          aria-label="Close"
          :disabled="busy"
          @click="requestClose"
        >
          <svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true">
            <path
              d="M5 5l10 10M15 5L5 15"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
            />
          </svg>
        </button>
      </header>
      <div class="dialog-body">
        <slot />
      </div>
      <footer v-if="$slots.footer" class="dialog-footer">
        <slot name="footer" />
      </footer>
    </div>
  </dialog>
</template>

<style scoped>
.dialog {
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--text);
  width: min(520px, calc(100vw - 32px));
  max-height: calc(100dvh - 32px);
  overflow: visible;
}
.dialog::backdrop {
  background: rgb(15 16 14 / 0.55);
  backdrop-filter: blur(2px);
}
.dialog[open] {
  animation: dialog-in 160ms ease-out;
}
.dialog[open]::backdrop {
  animation: fade-in 160ms ease-out;
}
.dialog-panel {
  display: flex;
  flex-direction: column;
  max-height: calc(100dvh - 32px);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  box-shadow: 0 24px 48px rgb(0 0 0 / 0.18);
  overflow: hidden;
}
.dialog-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.1rem 1.25rem 0.25rem;
}
.dialog-header h2 {
  margin: 0;
  font-size: 1.15rem;
}
.close {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border: 0;
  border-radius: 8px;
  background: none;
  color: var(--text-muted);
  cursor: pointer;
}
.close:hover:not(:disabled) {
  background: var(--surface-muted);
  color: var(--text);
}
.dialog-body {
  padding: 0.75rem 1.25rem 1.25rem;
  overflow-y: auto;
}
.dialog-footer {
  display: flex;
  flex-wrap: wrap-reverse;
  justify-content: flex-end;
  gap: 0.5rem;
  padding: 0.9rem 1.25rem;
  border-top: 1px solid var(--border);
  background: var(--surface-muted);
}
@keyframes dialog-in {
  from {
    opacity: 0;
    transform: translateY(8px) scale(0.98);
  }
}
@keyframes fade-in {
  from {
    opacity: 0;
  }
}
@media (prefers-reduced-motion: reduce) {
  .dialog[open],
  .dialog[open]::backdrop {
    animation: none;
  }
}
@media (max-width: 480px) {
  .dialog-footer :deep(.btn) {
    flex: 1;
  }
}
</style>
