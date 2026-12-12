<script setup lang="ts">
import type { Comparable, Prediction } from '@/api/api'
import { form } from '@/form'
import { usd } from '@/format'
import AppIcon from './AppIcon.vue'
import PropertyArt from './PropertyArt.vue'

defineProps<{ result: Prediction }>()

function place(listing: Comparable) {
  const area =
    listing.borey_name !== 'No Borey' ? listing.borey_name : listing.commune !== 'Unknown' ? listing.commune : ''
  return [area, listing.district].filter(Boolean).join(', ')
}
</script>

<template>
  <div>
    <h2 class="text-base font-semibold">Similar listings</h2>
    <p class="text-xs text-neutral-500">{{ result.comparables.length }} closest matches · drawings, not photos</p>

    <ul class="mt-3 grid grid-cols-[repeat(auto-fill,minmax(14rem,1fr))] gap-3">
      <li
        v-for="(listing, index) in result.comparables"
        :key="index"
        class="overflow-hidden rounded border border-neutral-200 hover:border-black"
      >
        <PropertyArt :type="listing.property_type" class="h-40 w-full" />
        <div class="p-3">
          <p class="text-xl font-bold">{{ usd(listing.price_usd) }}</p>
          <div class="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-sm">
            <span class="flex items-center gap-1" title="Bedrooms"><AppIcon name="bed" />{{ listing.bedrooms ?? '–' }}</span>
            <span class="flex items-center gap-1" title="Bathrooms"><AppIcon name="bath" />{{ listing.bathrooms ?? '–' }}</span>
            <span class="flex items-center gap-1" title="Area"><AppIcon name="area" />{{ listing.area_m2 }} m²</span>
          </div>
          <p class="mt-1 truncate text-xs text-neutral-500" :title="place(listing)">{{ place(listing) }}</p>
          <p class="text-xs text-neutral-500">
            {{ usd(listing.price_per_m2) }} per m²<span v-if="listing.district !== form.district"> · other district</span>
          </p>
        </div>
      </li>
    </ul>
  </div>
</template>
