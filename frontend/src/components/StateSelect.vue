<script setup lang="ts">
import { onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useReferenceStore } from '@/stores/reference'

/** <select> of US states, loaded from the backend. v-model is the state code ('' = none). */
// Two root nodes (select + error), so pass class/attrs on to the <select> explicitly.
defineOptions({ inheritAttrs: false })
const model = defineModel<string>({ required: true })
defineProps<{
  id?: string
  /** Label of the empty option, e.g. "Select a state" or "All states". */
  placeholder: string
  /** Whether the empty option can be chosen (a filter) or is only a prompt (a required field). */
  allowEmpty?: boolean
  required?: boolean
}>()

const reference = useReferenceStore()
const { usStates, usStatesLoading, usStatesError } = storeToRefs(reference)

onMounted(reference.loadUsStates)
</script>

<template>
  <select
    v-bind="$attrs"
    :id="id"
    v-model="model"
    :required="required"
    :disabled="usStatesLoading && !usStates.length"
    :aria-invalid="usStatesError ? true : undefined"
  >
    <option value="" :disabled="!allowEmpty">
      {{ usStatesLoading && !usStates.length ? 'Loading states…' : placeholder }}
    </option>
    <option v-for="s in usStates" :key="s.code" :value="s.code">{{ s.name }}</option>
  </select>
  <span v-if="usStatesError" class="error">
    Couldn't load the list of states.
    <button type="button" class="link-button" @click="reference.loadUsStates">Try again</button>
  </span>
</template>

<style scoped>
.link-button {
  border: 0;
  padding: 0;
  background: none;
  color: inherit;
  font: inherit;
  text-decoration: underline;
  cursor: pointer;
}
</style>
