<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, useTemplateRef, watch } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import type { Options, Prediction } from '@/api/api'
import { DISTRICTS, PROVINCES, type LatLng } from '@/coordinates'
import { form } from '@/form'
import { shortUsd, usd } from '@/format'
import AppIcon from './AppIcon.vue'
import PropertyArt from './PropertyArt.vue'

const props = defineProps<{ options: Options; result?: Prediction }>()

const container = useTemplateRef('container')
const card = useTemplateRef('card') // moved by Leaflet into the popup; Vue keeps it up to date there
let map: L.Map
let pins: L.LayerGroup
let popup: L.Popup
let observer: ResizeObserver

const stats = computed(() =>
  props.options.district_stats.filter((s) => s.property_type === form.property_type && s.province === form.province),
)

const centre = (): LatLng => DISTRICTS[form.district] ?? PROVINCES[form.province] ?? PROVINCES['Phnom Penh']!

function pin(position: LatLng, text: string, active: boolean) {
  const html = `<span class="pin${active ? ' pin-active' : ''}">${text}</span>`
  return L.marker(position, {
    icon: L.divIcon({ className: '', iconSize: [0, 0], html }),
    zIndexOffset: active ? 1000 : 0,
  })
}

function draw() {
  pins.clearLayers()
  popup.remove()
  for (const s of stats.value) {
    const position = DISTRICTS[s.district]
    if (!position || s.district === form.district) continue
    pin(position, shortUsd(s.median_price_per_m2), false)
      .bindTooltip(`${s.district} · ${s.listings} listings`, { direction: 'top', offset: [0, -32] })
      .on('click', () => (form.district = s.district))
      .addTo(pins)
  }
  if (!form.district) return
  const median = stats.value.find((s) => s.district === form.district)?.median_price_per_m2
  const text = props.result ? shortUsd(props.result.price_usd) : median ? shortUsd(median) : '●'
  pin(centre(), text, true).addTo(pins)
  if (props.result) popup.setLatLng(centre()).setContent(card.value!).openOn(map)
}

// with a popup above the pin, the pin sits below the middle of the map
function focus() {
  const zoom = form.district ? 13 : 12
  const target = map.project(centre(), zoom).subtract([0, props.result ? 110 : 0])
  map.setView(map.unproject(target, zoom), zoom, { animate: false })
}

onMounted(() => {
  map = L.map(container.value!, { zoomControl: false }).setView(centre(), 12)
  L.control.zoom({ position: 'topright' }).addTo(map)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
    maxZoom: 18,
  }).addTo(map)
  pins = L.layerGroup().addTo(map)
  popup = L.popup({
    closeButton: false,
    closeOnClick: false,
    autoClose: false,
    autoPan: false,
    offset: [0, -34],
    minWidth: 240,
    maxWidth: 240,
  })
  // the map changes size when panels open or close
  observer = new ResizeObserver(() => {
    map.invalidateSize()
    focus()
  })
  observer.observe(container.value!)
  draw()
  focus()
})

onBeforeUnmount(() => {
  observer.disconnect()
  map.remove()
})

// post: the popup card has to be rendered before the popup measures it
watch([stats, () => form.district, () => props.result], draw, { flush: 'post' })
watch([() => form.province, () => form.district, () => props.result], focus, { flush: 'post' })
</script>

<template>
  <div class="size-full">
    <div ref="container" class="size-full" role="region" aria-label="Map of median price per square metre by district" />
    <div class="hidden">
      <div ref="card">
        <PropertyArt :type="form.property_type" class="h-24 w-full" />
        <div v-if="result" class="p-3">
          <span class="block text-xl font-bold">{{ usd(result.price_usd) }}</span>
          <div class="mt-1 flex flex-wrap gap-x-3 text-xs">
            <span class="flex items-center gap-1"><AppIcon name="area" />{{ form.area_m2 }} m²</span>
            <span v-if="typeof form.bedrooms === 'number'" class="flex items-center gap-1">
              <AppIcon name="bed" />{{ form.bedrooms }} bed
            </span>
            <span v-if="typeof form.bathrooms === 'number'" class="flex items-center gap-1">
              <AppIcon name="bath" />{{ form.bathrooms }} bath
            </span>
          </div>
          <span class="mt-1 block text-xs text-neutral-500">
            {{ form.property_type }} in {{ form.district }}, {{ form.province }}
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<style>
.pin {
  position: absolute;
  translate: -50% calc(-100% - 7px);
  white-space: nowrap;
  border: 1px solid white;
  border-radius: 4px;
  background: #111;
  padding: 0.2rem 0.55rem;
  font-size: 0.8rem;
  font-weight: 600;
  color: white;
  box-shadow: 0 2px 6px rgb(0 0 0 / 0.3);
}
/* the point under each pin */
.pin::after {
  content: '';
  position: absolute;
  top: 100%;
  left: 50%;
  translate: -50% 0;
  border: 6px solid transparent;
  border-bottom: 0;
  border-top-color: var(--pin-colour, #111);
}
/* hover and selected turn white, so they stand out from the black ones */
.pin:hover,
.pin-active {
  --pin-colour: white;
  border-color: #111;
  background: white;
  color: #111;
}
.pin-active {
  --pin-colour: #111;
  border-width: 2px;
  font-size: 0.95rem;
}
.leaflet-popup-content-wrapper {
  overflow: hidden;
  padding: 0;
  border-radius: 4px;
}
.leaflet-popup-content {
  margin: 0;
  line-height: 1.4;
}
</style>
