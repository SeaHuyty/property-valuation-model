<script setup lang="ts">
import { onMounted, ref, shallowRef, watch } from 'vue'
import { getOptions, predict, type Options, type Prediction } from '@/api/api'
import AppIcon from '@/components/AppIcon.vue'
import DistrictGrid from '@/components/DistrictGrid.vue'
import DistrictMap from '@/components/DistrictMap.vue'
import EstimateCard from '@/components/EstimateCard.vue'
import PropertyForm from '@/components/PropertyForm.vue'
import ResultPanel from '@/components/ResultPanel.vue'
import { form, toInput } from '@/form'

const views = ['map', 'grid'] as const

const options = shallowRef<Options>()
const result = shallowRef<Prediction>()
const error = ref('')
const loading = ref(false)
const view = ref<(typeof views)[number]>('map')
const settingsOpen = ref(true)
let formVersion = 0 // lets a reply for an already edited form be ignored

async function loadOptions() {
  error.value = ''
  try {
    options.value = await getOptions()
  } catch (e) {
    error.value = (e as Error).message
  }
}

async function estimate() {
  const version = formVersion
  loading.value = true
  error.value = ''
  result.value = undefined
  try {
    const reply = await predict(toInput())
    if (version === formVersion) result.value = reply
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    loading.value = false
  }
}

// an estimate no longer matches the form once the form is edited
function clearResult() {
  formVersion++
  result.value = undefined
  error.value = ''
}

watch(form, clearResult, { flush: 'sync' })
onMounted(loadOptions)
</script>

<template>
  <div class="flex min-h-screen flex-col lg:h-screen">
    <header class="grid items-center gap-3 border-b border-neutral-200 px-4 py-2.5 xl:grid-cols-[1fr_auto_1fr]">
      <h1 class="flex items-center gap-2 text-base font-bold whitespace-nowrap">
        <span class="grid size-7 place-items-center rounded bg-black text-white"><AppIcon name="House" /></span>
        Property Valuation
      </h1>
      <nav
        v-if="options"
        class="flex max-w-full gap-1 overflow-x-auto [scrollbar-width:none] xl:justify-center"
        aria-label="Property type"
      >
        <button
          v-for="type in options.property_types"
          :key="type"
          type="button"
          class="flex items-center gap-1.5 rounded px-3 py-1.5 text-sm whitespace-nowrap"
          :class="form.property_type === type ? 'bg-black text-white' : 'text-neutral-500 hover:bg-neutral-100'"
          :aria-pressed="form.property_type === type"
          @click="form.property_type = type"
        >
          <AppIcon :name="type" />{{ type }}
        </button>
      </nav>
      <div
        class="flex justify-self-start rounded border border-neutral-300 p-0.5 xl:justify-self-end"
        role="group"
        aria-label="View"
      >
        <button
          v-for="v in views"
          :key="v"
          type="button"
          class="flex items-center gap-1.5 rounded px-3 py-1 text-sm capitalize"
          :class="view === v ? 'bg-black text-white' : 'text-neutral-500 hover:bg-neutral-100'"
          :aria-pressed="view === v"
          @click="view = v"
        >
          <AppIcon :name="v" />{{ v }}
        </button>
      </div>
    </header>

    <p v-if="error" role="alert" class="border-b border-black px-4 py-2 text-sm font-medium">
      {{ error }}
      <button v-if="!options" type="button" class="ml-2 font-semibold underline" @click="loadOptions">Retry</button>
    </p>

    <main v-if="options" class="flex flex-1 flex-col lg:min-h-0 lg:flex-row">
      <aside
        class="border-b border-neutral-200 lg:shrink-0 lg:overflow-y-auto lg:border-r lg:border-b-0"
        :class="settingsOpen ? 'lg:w-80' : 'lg:w-12'"
      >
        <button
          type="button"
          class="flex w-full items-center gap-2 p-4 text-sm font-semibold hover:bg-neutral-100"
          :class="{ 'lg:h-full lg:flex-col lg:px-0': !settingsOpen }"
          :aria-expanded="settingsOpen"
          @click="settingsOpen = !settingsOpen"
        >
          <AppIcon name="panel" />
          <span :class="{ 'lg:[writing-mode:vertical-rl]': !settingsOpen }">Property details</span>
          <span class="ml-auto text-xs font-normal text-neutral-500" :class="{ 'lg:hidden': !settingsOpen }">
            {{ settingsOpen ? 'Close' : 'Open' }}
          </span>
        </button>
        <div v-show="settingsOpen" class="px-4 pb-5">
          <PropertyForm :options="options" :loading="loading" @submit="estimate" />
        </div>
      </aside>

      <!-- map view: the results sit between the settings and the map -->
      <div
        v-if="result && view === 'map'"
        class="space-y-6 border-b border-neutral-200 p-4 lg:w-[clamp(22rem,40vw,42rem)] lg:shrink-0 lg:overflow-y-auto lg:border-r lg:border-b-0"
      >
        <EstimateCard :result="result" />
        <ResultPanel :result="result" />
      </div>

      <!-- v-show keeps the map where it was while the grid is open; isolate keeps its z-indexes inside -->
      <div v-show="view === 'map'" class="relative isolate h-96 min-w-0 lg:h-auto lg:flex-1">
        <DistrictMap :options="options" :result="result" />
        <p
          class="pointer-events-none absolute top-3 left-3 z-[1000] rounded border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium"
        >
          Median price per m² · {{ form.property_type }}
        </p>
      </div>

      <div v-if="view === 'grid'" class="min-w-0 flex-1 p-4 lg:overflow-y-auto">
        <div v-if="result" class="flex flex-col gap-6 xl:flex-row xl:items-start">
          <EstimateCard :result="result" class="rounded border border-neutral-200 p-4 xl:w-80 xl:shrink-0" />
          <ResultPanel :result="result" class="flex-1" />
        </div>
        <DistrictGrid v-else :options="options" />
      </div>
    </main>
    <p v-else-if="!error" class="p-4 text-neutral-500">Loading…</p>
  </div>
</template>
