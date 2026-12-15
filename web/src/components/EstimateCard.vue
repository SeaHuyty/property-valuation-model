<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Prediction } from '@/api/api'
import { usd } from '@/format'
import { checkPrice } from '@/priceCheck'
import { form } from '@/form'
import AppIcon from './AppIcon.vue'
import EstimateFactors from './EstimateFactors.vue'

const props = defineProps<{ result: Prediction }>()

defineEmits<{ close: [] }>()

const asking = ref<number | ''>('')
const verdict = computed(() => (typeof asking.value === 'number' ? checkPrice(asking.value, props.result) : undefined))

const median = (values: number[]) => {
  const sorted = [...values].sort((a, b) => a - b)
  const mid = sorted.length >> 1
  return sorted.length % 2 ? sorted[mid]! : (sorted[mid - 1]! + sorted[mid]!) / 2
}
// what similar listings in the same district are asking, to set beside the model's estimate
const market = computed(() => {
  const listings = props.result.comparables
  if (!listings.length) return undefined
  const price = median(listings.map((c) => c.price_usd))
  return {
    count: listings.length,
    price,
    perM2: median(listings.map((c) => c.price_per_m2)),
    difference: props.result.price_usd / price - 1,
  }
})

// where a price sits between the low and high ends of the range, kept on the bar
function position(price: number) {
  const { price_low_usd, price_high_usd } = props.result
  return Math.min(100, Math.max(0, ((price - price_low_usd) / (price_high_usd - price_low_usd)) * 100))
}
</script>

<template>
  <section class="relative">
    <button
      type="button"
      class="absolute top-0 right-0 grid size-7 place-items-center rounded text-neutral-500 hover:bg-neutral-100 hover:text-black"
      title="Close estimate"
      aria-label="Close estimate"
      @click="$emit('close')"
    >
      <AppIcon name="close" />
    </button>
    <p class="text-xs font-medium text-neutral-500">Estimated asking price</p>
    <p class="text-3xl font-bold tracking-tight">{{ usd(result.price_usd) }}</p>
    <p class="text-xs text-neutral-500">{{ usd(result.price_per_m2) }} per m² of {{ result.area_type }} area</p>

    <ul v-if="result.warnings.length" class="mt-3 space-y-1 rounded border border-neutral-300 p-3 text-xs">
      <li v-for="warning in result.warnings" :key="warning" class="flex gap-2"><AppIcon name="alert" />{{ warning }}</li>
    </ul>

    <div v-if="market" class="mt-3 rounded border border-neutral-200 p-3 text-xs">
      <p class="font-semibold">Similar listings in {{ form.district }}</p>
      <p class="mt-1 text-neutral-600">
        Median asking price <span class="font-semibold text-black">{{ usd(market.price) }}</span>
        · <span class="font-semibold text-black">{{ usd(market.perM2) }}</span> per m²
      </p>
      <p class="mt-1 text-neutral-500">
        The model's estimate is {{ Math.round(Math.abs(market.difference) * 100) }}%
        {{ market.difference < 0 ? 'below' : 'above' }} the median of {{ market.count }} listings.
      </p>
    </div>

    <div class="mt-4">
      <div class="relative h-1 bg-neutral-200">
        <div
          class="absolute top-1/2 size-3 -translate-1/2 rounded border-2 border-black bg-white"
          :style="{ left: `${position(result.price_usd)}%` }"
          title="Estimate"
        />
        <div
          v-if="verdict && typeof asking === 'number'"
          class="absolute top-1/2 h-4 w-1 -translate-1/2 bg-black transition-all"
          :style="{ left: `${position(asking)}%` }"
          title="Asking price"
        />
      </div>
      <div class="mt-2 flex justify-between text-xs font-semibold">
        <span>{{ usd(result.price_low_usd) }}</span>
        <span>{{ usd(result.price_high_usd) }}</span>
      </div>
      <p class="mt-1 text-xs text-neutral-500">
        In testing, {{ Math.round(result.range_coverage * 100) }}% of actual listing prices fell within a range like
        this.
      </p>
    </div>

    <EstimateFactors :result="result" />

    <label class="mt-4 block">
      <span class="label">Check a seller's price (USD)</span>
      <input v-model.number="asking" class="field" type="number" min="1000" step="any" placeholder="e.g. 130000" />
    </label>
    <div aria-live="polite">
      <div v-if="verdict" class="mt-2 rounded border border-black p-3">
        <p class="text-sm font-bold">{{ verdict.title }}</p>
        <p class="mt-0.5 text-xs text-neutral-600">{{ verdict.detail }}</p>
      </div>
    </div>
  </section>
</template>
