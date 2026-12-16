<script setup lang="ts">
import { computed } from 'vue'
import type { Options } from '@/api/api'
import { form } from '@/form'
import { usd } from '@/format'

const props = defineProps<{ options: Options }>()

const stats = computed(() =>
  props.options.district_stats
    .filter((s) => s.property_type === form.property_type && s.province === form.province)
    .sort((a, b) => b.listings - a.listings),
)
</script>

<template>
  <div>
    <h2 class="text-base font-semibold">{{ form.property_type }} prices in {{ form.province }}</h2>
    <p class="text-xs text-neutral-500">Typical asking price and median price per m². Choose a district, then estimate.</p>
    <p v-if="!stats.length" class="mt-4 text-sm text-neutral-500">No listings of this type here.</p>
    <ul class="mt-4 grid grid-cols-[repeat(auto-fill,minmax(11rem,1fr))] gap-3">
      <li v-for="s in stats" :key="s.district">
        <button
          type="button"
          class="w-full overflow-hidden rounded border text-left hover:border-black"
          :class="form.district === s.district ? 'border-black ring-1 ring-black' : 'border-neutral-200'"
          :aria-pressed="form.district === s.district"
          @click="form.district = s.district"
        >
          <span class="flex h-20 w-full items-center justify-center bg-neutral-100 px-2 text-center text-base font-bold text-neutral-500">
            No photo available
          </span>
          <span class="block p-3">
            <span class="block text-base font-bold">{{ usd(s.median_price_usd) }}</span>
            <span class="block text-sm">{{ s.district }}</span>
            <span class="block text-xs">{{ usd(s.median_price_per_m2) }} per m²</span>
            <span class="block text-xs text-neutral-500">{{ s.listings }} listings</span>
          </span>
        </button>
      </li>
    </ul>
  </div>
</template>
