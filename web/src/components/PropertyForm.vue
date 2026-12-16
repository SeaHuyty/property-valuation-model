<script setup lang="ts">
import { computed } from 'vue'
import type { Options } from '@/api/api'
import { form } from '@/form'
import AppIcon from './AppIcon.vue'
import BoreyPicker from './BoreyPicker.vue'

const props = defineProps<{ options: Options; loading: boolean }>()
const emit = defineEmits<{ submit: [] }>()

const amenities = [
  ['has_parking', 'Parking', false],
  ['has_lift', 'Lift', true],
  ['has_pool', 'Pool', false],
  ['has_gym', 'Gym', true],
  ['has_sauna', 'Sauna', true],
  ['on_main_road', 'On main road', false],
] as const

const rooms = [
  ['bedrooms', 'Bedrooms', 12],
  ['bathrooms', 'Bathrooms', 14],
] as const

const isCondo = computed(() => form.property_type === 'Condo')
const shownAmenities = computed(() => amenities.filter(([, , condoOnly]) => isCondo.value || !condoOnly))
const provinces = computed(() => Object.keys(props.options.locations).sort())
const districts = computed(() => Object.keys(props.options.locations[form.province] ?? {}).sort())
const communes = computed(() =>
  (props.options.locations[form.province]?.[form.district] ?? []).filter((c) => c !== 'Unknown'),
)

function step(key: 'bedrooms' | 'bathrooms', by: 1 | -1, max: number) {
  const value = form[key]
  if (typeof value !== 'number') form[key] = by === 1 ? 1 : null
  else form[key] = value + by < 0 ? null : Math.min(value + by, max)
}
</script>

<template>
  <form class="space-y-5" @submit.prevent="emit('submit')">
    <section>
      <h3 class="mb-3 text-sm font-semibold">Property type</h3>
      <div class="flex flex-wrap gap-2" role="group" aria-label="Property type">
        <button
          v-for="type in options.property_types"
          :key="type"
          type="button"
          class="flex items-center gap-1.5 rounded border px-3 py-1.5 text-sm whitespace-nowrap"
          :class="
            form.property_type === type
              ? 'border-black bg-black text-white'
              : 'border-neutral-200 text-neutral-600 hover:border-neutral-300'
          "
          :aria-pressed="form.property_type === type"
          @click="form.property_type = type"
        >
          <AppIcon :name="type" />{{ type }}
        </button>
      </div>
    </section>

    <section class="grid grid-cols-2 gap-3">
      <h3 class="col-span-2 text-sm font-semibold">Location</h3>
      <label>
        <span class="label">Province</span>
        <select v-model="form.province" class="field">
          <option v-for="province in provinces" :key="province">{{ province }}</option>
        </select>
      </label>
      <label>
        <span class="label">District / Khan</span>
        <select v-model="form.district" class="field" required>
          <option value="" disabled>Choose or click map</option>
          <option v-for="district in districts" :key="district">{{ district }}</option>
        </select>
      </label>
      <label>
        <span class="label">Commune / Sangkat</span>
        <select v-model="form.commune" class="field" :disabled="!form.district">
          <option value="Unknown">Not sure</option>
          <option v-for="commune in communes" :key="commune">{{ commune }}</option>
        </select>
      </label>
      <BoreyPicker v-model="form.borey_name" :options="options.boreys.filter((b) => b !== 'No Borey')" />
    </section>

    <section class="space-y-3">
      <h3 class="text-sm font-semibold">Size and rooms</h3>
      <label class="block">
        <span class="label">{{ isCondo ? 'Floor area (m²)' : 'Land area (m²)' }}</span>
        <input
          v-model.number="form.area_m2"
          class="field"
          type="number"
          step="any"
          :min="options.min_area_m2[form.property_type]"
          max="20000"
          :placeholder="`At least ${options.min_area_m2[form.property_type]}`"
          required
        />
      </label>

      <div class="grid grid-cols-2 gap-3">
        <div v-for="[key, text, max] in rooms" :key="key">
          <span class="label">{{ text }}</span>
          <div class="flex h-11 items-center justify-between rounded border border-neutral-300 px-1.5">
            <button
              type="button"
              class="size-8 rounded bg-neutral-100 text-lg leading-none hover:text-black"
              :aria-label="`Fewer ${text.toLowerCase()}`"
              @click="step(key, -1, max)"
            >
              −
            </button>
            <output class="text-sm font-medium">{{ typeof form[key] === 'number' ? form[key] : 'Any' }}</output>
            <button
              type="button"
              class="size-8 rounded bg-neutral-100 text-lg leading-none hover:text-black"
              :aria-label="`More ${text.toLowerCase()}`"
              @click="step(key, 1, max)"
            >
              +
            </button>
          </div>
        </div>
      </div>
    </section>

    <section>
      <h3 class="text-sm font-semibold">More details</h3>

      <div class="mt-3 grid grid-cols-2 gap-3">
        <label v-if="isCondo" class="col-span-2">
          <span class="label">Floor level</span>
          <input v-model.number="form.floor_level" class="field" type="number" min="0" max="70" />
        </label>
        <template v-else>
          <label>
            <span class="label">Land width (m)</span>
            <input v-model.number="form.land_width_m" class="field" type="number" step="any" min="0.1" max="200" />
          </label>
          <label>
            <span class="label">Land length (m)</span>
            <input v-model.number="form.land_length_m" class="field" type="number" step="any" min="0.1" max="300" />
          </label>
        </template>

        <label class="col-span-2">
          <span class="label">Title deed</span>
          <select v-model="form.title_deed" class="field">
            <option v-for="deed in options.title_deeds" :key="deed" :value="deed">
              {{ deed === 'Unknown' ? 'Not sure' : deed }}
            </option>
          </select>
        </label>

        <div class="col-span-2">
          <span class="label">Features</span>
          <div class="flex flex-wrap gap-2">
            <label
              v-for="[key, text] in shownAmenities"
              :key="key"
              class="cursor-pointer rounded border border-neutral-200 px-3.5 py-1.5 text-sm text-neutral-600 select-none hover:border-neutral-300 has-checked:border-black has-checked:bg-black has-checked:text-white has-focus-visible:outline-2 has-focus-visible:outline-black"
            >
              <input v-model="form[key]" type="checkbox" class="sr-only" />
              {{ text }}
            </label>
          </div>
        </div>
      </div>
    </section>

    <div>
      <button
        type="submit"
        class="h-12 w-full rounded bg-black text-sm font-semibold text-white transition hover:bg-neutral-700 disabled:opacity-60"
        :disabled="loading"
      >
        {{ loading ? 'Estimating…' : 'Estimate price' }}
      </button>
      <p class="mt-2 text-center text-xs text-neutral-500">Leave anything you don't know. A typical value is used.</p>
    </div>
  </form>
</template>
