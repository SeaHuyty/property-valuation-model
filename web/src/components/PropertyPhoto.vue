<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'
import { analyzeImage } from '@/api/api'
import { form } from '@/form'
import { photoAnalysis } from '@/photo'

const props = defineProps<{ types: string[] }>()

const preview = ref('')
const busy = ref(false)
const error = ref('')
const input = ref<HTMLInputElement>()

const percent = (p: number) => `${Math.round(p * 100)}%`

async function choose(event: Event) {
  const file = (event.target as HTMLInputElement).files?.[0]
  if (!file) return
  error.value = ''
  if (!file.type.startsWith('image/')) return void (error.value = 'Choose an image file (JPG, PNG or WebP).')
  URL.revokeObjectURL(preview.value)
  preview.value = URL.createObjectURL(file)
  busy.value = true
  photoAnalysis.value = undefined
  try {
    const reply = await analyzeImage(file)
    photoAnalysis.value = reply
    // the form follows the best guess; the buttons below let the user pick another type
    const best = reply.type_guesses.find((g) => props.types.includes(g.property_type))
    if (best) form.property_type = best.property_type
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    busy.value = false
  }
}

function remove() {
  URL.revokeObjectURL(preview.value)
  preview.value = ''
  error.value = ''
  photoAnalysis.value = undefined
  if (input.value) input.value.value = ''
}
onBeforeUnmount(() => URL.revokeObjectURL(preview.value))
</script>

<template>
  <section class="space-y-2">
    <h3 class="text-sm font-semibold">Photo <span class="font-normal text-neutral-500">(optional)</span></h3>

    <label
      v-if="!preview"
      class="flex h-28 cursor-pointer flex-col items-center justify-center gap-1 rounded border border-dashed border-neutral-300 text-center text-sm text-neutral-500 hover:border-black has-focus-visible:outline-2 has-focus-visible:outline-black"
    >
      <span class="font-medium text-black">Upload a photo of the property</span>
      <span class="text-xs">We guess the type and find listings that look alike</span>
      <input ref="input" type="file" accept="image/*" class="sr-only" @change="choose" />
    </label>

    <div v-else class="space-y-2">
      <div class="relative">
        <img :src="preview" alt="Your uploaded property photo" class="h-40 w-full rounded object-cover" />
        <button
          type="button"
          class="absolute top-2 right-2 rounded bg-black px-2.5 py-1 text-xs font-semibold text-white hover:bg-neutral-700"
          @click="remove"
        >
          Remove
        </button>
      </div>
      <p v-if="busy" class="text-xs text-neutral-500">Reading the photo…</p>
      <div v-else-if="photoAnalysis" class="space-y-1.5">
        <p class="text-xs text-neutral-500">Looks like (tap to change the type):</p>
        <div class="flex flex-wrap gap-2">
          <button
            v-for="guess in photoAnalysis.type_guesses"
            :key="guess.property_type"
            type="button"
            class="rounded border px-3 py-1.5 text-sm"
            :class="
              form.property_type === guess.property_type
                ? 'border-black bg-black text-white'
                : 'border-neutral-300 hover:border-black'
            "
            :aria-pressed="form.property_type === guess.property_type"
            @click="form.property_type = guess.property_type"
          >
            {{ guess.property_type }} · {{ percent(guess.probability) }}
          </button>
        </div>
        <p class="text-xs text-neutral-500">
          A photo cannot show the location or exact size, so fill those in below.
        </p>
      </div>
    </div>
    <p v-if="error" role="alert" class="text-xs font-medium">{{ error }}</p>
  </section>
</template>
