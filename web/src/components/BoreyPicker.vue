<script setup lang="ts">
// A text box with suggestions that shows a few at a time, since there are hundreds of projects.
import { computed, ref, watch } from 'vue'

const PAGE = 10

const props = defineProps<{ options: string[] }>()
const value = defineModel<string>({ required: true })
const open = ref(false)
const limit = ref(PAGE)

const matches = computed(() => {
  const query = value.value.trim().toLowerCase()
  // once a project is picked, reopening lists them all again
  if (props.options.includes(value.value)) return props.options
  return props.options.filter((o) => o.toLowerCase().includes(query))
})

watch(value, () => (limit.value = PAGE))

function pick(option: string) {
  value.value = option
  open.value = false
}
</script>

<template>
  <div class="relative" @focusout="open = false" @keydown.esc="open = false">
    <label for="borey" class="label">Borey / project</label>
    <input
      id="borey"
      v-model="value"
      class="field"
      placeholder="None"
      autocomplete="off"
      :aria-expanded="open"
      @focus="open = true"
      @click="open = true"
      @input="open = true"
    />
    <!-- mousedown.prevent keeps the focus in the text box while the list is used -->
    <div
      v-if="open"
      class="absolute right-0 z-20 mt-1 max-h-64 w-64 overflow-y-auto rounded border border-neutral-300 bg-white py-1 shadow-md"
      @mousedown.prevent
    >
      <button
        v-for="option in matches.slice(0, limit)"
        :key="option"
        type="button"
        class="block w-full px-3 py-1.5 text-left text-sm hover:bg-neutral-100"
        @click="pick(option)"
      >
        {{ option }}
      </button>
      <p v-if="!matches.length" class="px-3 py-1.5 text-sm text-neutral-500">No match in the data</p>
      <button
        v-if="matches.length > limit"
        type="button"
        class="block w-full border-t border-neutral-200 px-3 py-2 text-left text-xs font-semibold underline"
        @click="limit += PAGE"
      >
        Show more ({{ matches.length - limit }} left)
      </button>
    </div>
  </div>
</template>
