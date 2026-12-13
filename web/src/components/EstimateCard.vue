<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Prediction } from '@/api/api'
import { usd } from '@/format'
import { checkPrice } from '@/priceCheck'
import AppIcon from './AppIcon.vue'

const props = defineProps<{ result: Prediction }>()

const asking = ref<number | ''>('')
const verdict = computed(() => (typeof asking.value === 'number' ? checkPrice(asking.value, props.result) : undefined))

// where a price sits between the low and high ends of the range, kept on the bar
function position(price: number) {
  const { price_low_usd, price_high_usd } = props.result
  return Math.min(100, Math.max(0, ((price - price_low_usd) / (price_high_usd - price_low_usd)) * 100))
}
</script>

<template>
  <section>
    <p class="text-xs font-medium text-neutral-500">Estimated asking price</p>
    <p class="text-3xl font-bold tracking-tight">{{ usd(result.price_usd) }}</p>
    <p class="text-xs text-neutral-500">{{ usd(result.price_per_m2) }} per m² of {{ result.area_type }} area</p>

    <ul v-if="result.warnings.length" class="mt-3 space-y-1 rounded border border-neutral-300 p-3 text-xs">
      <li v-for="warning in result.warnings" :key="warning" class="flex gap-2"><AppIcon name="alert" />{{ warning }}</li>
    </ul>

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
