<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { Comparable, Prediction } from '@/api/api'
import { usd } from '@/format'
import { photoAnalysis } from '@/photo'
import AppIcon from './AppIcon.vue'

const props = defineProps<{ result: Prediction }>()

const PAGE_SIZE = 6
const page = ref(1)
const pages = computed(() => Math.max(1, Math.ceil(props.result.comparables.length / PAGE_SIZE)))
watch(() => props.result, () => (page.value = 1)) // a new estimate starts on the first page
const first = computed(() => (page.value - 1) * PAGE_SIZE)
// listings with a photo first; within each group by price, in the order chosen
const ascending = ref(true)
const sorted = computed(() =>
  [...props.result.comparables].sort(
    (a, b) =>
      Number(!a.image_url) - Number(!b.image_url) || (ascending.value ? a.price_usd - b.price_usd : b.price_usd - a.price_usd),
  ),
)
const visible = computed(() => sorted.value.slice(first.value, first.value + PAGE_SIZE))
function toggleOrder() {
  ascending.value = !ascending.value
  page.value = 1
}
const photoOpen = ref(true) // the "looks like your photo" section can be folded away
const hasPhotos = () => props.result.comparables.some((c) => c.image_url)
// photos live on the seller's site and may be gone: show a "No image available" note for those
const broken = ref(new Set<string>())
const photo = (c: Comparable) => (c.image_url && !broken.value.has(c.image_url) ? c.image_url : null)

function place(listing: Comparable) {
  const area =
    listing.borey_name !== 'No Borey' ? listing.borey_name : listing.commune !== 'Unknown' ? listing.commune : ''
  return [area, listing.district].filter(Boolean).join(', ')
}
</script>

<template>
  <div>
    <section v-if="photoAnalysis?.similar.length" class="mb-6">
      <button type="button" class="flex w-full items-center justify-between gap-2 text-left"
        :aria-expanded="photoOpen" aria-controls="photo-matches" @click="photoOpen = !photoOpen">
        <span>
          <span class="block text-base font-semibold">Looks like your photo</span>
          <span class="block text-xs text-neutral-500">{{ photoAnalysis.similar.length }} listings with the most alike photos · photos from realestate.com.kh</span>
        </span>
        <span class="flex shrink-0 items-center gap-1 rounded border border-neutral-300 px-2.5 py-1 text-xs font-semibold hover:border-black">
          {{ photoOpen ? 'Hide' : 'Show' }}
          <AppIcon name="chevron" class="size-3 transition-transform" :class="{ 'rotate-180': photoOpen }" />
        </span>
      </button>
      <ul v-show="photoOpen" id="photo-matches" class="mt-3 grid grid-cols-[repeat(auto-fill,minmax(10rem,1fr))] gap-3">
        <li v-for="listing in photoAnalysis.similar" :key="listing.url ?? listing.image_url ?? ''"
          class="overflow-hidden rounded border border-neutral-200 hover:border-black">
          <a :href="listing.url ?? undefined" target="_blank" rel="noopener noreferrer" class="block" title="View the original listing">
            <img :src="listing.image_url!" :alt="`${listing.property_type} in ${listing.district}`" loading="lazy"
              referrerpolicy="no-referrer" class="h-28 w-full object-cover" />
            <div class="p-2">
              <p class="font-bold">{{ usd(listing.price_usd) }}</p>
              <p class="truncate text-xs text-neutral-500">{{ listing.property_type }} · {{ listing.district }}</p>
              <p v-if="listing.similarity != null" class="text-xs text-neutral-500">{{ Math.round(listing.similarity * 100) }}% alike</p>
            </div>
          </a>
        </li>
      </ul>
    </section>

    <h2 class="text-base font-semibold">Similar listings</h2>
    <p class="text-xs text-neutral-500">{{ result.comparables.length }} closest matches<template v-if="pages > 1"> · page {{ page }} of {{ pages }}</template><template v-if="hasPhotos()"> · photos from realestate.com.kh</template></p>

    <div v-if="result.comparables.length > 1" class="mt-2 flex items-center gap-2 text-xs text-neutral-500">
      With photos first, then by price
      <button type="button" class="flex items-center gap-1 rounded border border-neutral-300 px-2.5 py-1 font-semibold text-black hover:border-black"
        @click="toggleOrder">
        Price: {{ ascending ? 'low to high' : 'high to low' }}
        <AppIcon name="chevron" class="size-3 transition-transform" :class="{ 'rotate-180': !ascending }" />
      </button>
    </div>

    <p v-if="!result.comparables.length"
      class="mt-3 flex h-40 items-center justify-center rounded border border-dashed border-neutral-300 bg-neutral-100 px-4 text-center text-xl font-bold text-neutral-500">
      No photos available: no similar listings found
    </p>

    <ul class="mt-3 grid grid-cols-[repeat(auto-fill,minmax(14rem,1fr))] gap-3">
      <li
        v-for="(listing, index) in visible"
        :key="index"
        class="overflow-hidden rounded border border-neutral-200 hover:border-black"
      >
        <component :is="listing.url ? 'a' : 'div'" :href="listing.url ?? undefined" target="_blank" rel="noopener noreferrer"
          class="block" :title="listing.url ? 'View the original listing' : undefined">
          <img
            v-if="photo(listing)"
            :src="photo(listing)!"
            :alt="`${listing.property_type} in ${listing.district}`"
            loading="lazy"
            referrerpolicy="no-referrer"
            class="h-40 w-full object-cover"
            @error="broken.add(listing.image_url!)"
          />
          <div v-else class="flex h-40 w-full items-center justify-center bg-neutral-100 px-4 text-center text-xl font-bold text-neutral-500">
            No images available
          </div>
        </component>
        <div class="p-3">
          <p class="text-xl font-bold">{{ usd(listing.price_usd) }}</p>
          <div class="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-sm">
            <span class="flex items-center gap-1" title="Bedrooms"><AppIcon name="bed" />{{ listing.bedrooms ?? '–' }}</span>
            <span class="flex items-center gap-1" title="Bathrooms"><AppIcon name="bath" />{{ listing.bathrooms ?? '–' }}</span>
            <span class="flex items-center gap-1" title="Area"><AppIcon name="area" />{{ listing.area_m2 }} m²</span>
          </div>
          <p class="mt-1 truncate text-xs text-neutral-500" :title="place(listing)">{{ place(listing) }}</p>
          <p class="text-xs text-neutral-500">
            {{ usd(listing.price_per_m2) }} per m²          </p>
          <a v-if="listing.url" :href="listing.url" target="_blank" rel="noopener noreferrer"
            class="mt-1 inline-block text-xs underline">Photo &amp; listing: realestate.com.kh</a>
        </div>
      </li>
    </ul>

    <nav v-if="pages > 1" class="mt-3 flex flex-wrap items-center justify-center gap-1" aria-label="Listing pages">
      <button type="button" class="rounded border border-neutral-300 px-2.5 py-1 text-sm hover:border-black disabled:opacity-40 disabled:hover:border-neutral-300"
        :disabled="page === 1" @click="page--">Prev</button>
      <button v-for="n in pages" :key="n" type="button"
        class="min-w-8 rounded border px-2.5 py-1 text-sm"
        :class="n === page ? 'border-black bg-black text-white' : 'border-neutral-300 hover:border-black'"
        :aria-current="n === page ? 'page' : undefined" @click="page = n">{{ n }}</button>
      <button type="button" class="rounded border border-neutral-300 px-2.5 py-1 text-sm hover:border-black disabled:opacity-40 disabled:hover:border-neutral-300"
        :disabled="page === pages" @click="page++">Next</button>
    </nav>
  </div>
</template>
