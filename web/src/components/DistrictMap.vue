<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, shallowRef, useTemplateRef, watch } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import type { DistrictStat, Options, Prediction } from '@/api/api'
import { DISTRICTS, PROVINCES, type LatLng } from '@/coordinates'
import { form } from '@/form'
import { shortUsd, usd } from '@/format'

const props = defineProps<{ options: Options; result?: Prediction }>()

const SHAPES_URL = `${import.meta.env.BASE_URL}phnom-penh-districts.geojson`
const MIN_LISTINGS = 10
const COLOURS = ['#dbeafe', '#93c5fd', '#3b82f6', '#1d4ed8', '#1e3a8a']
const NO_DATA = '#d4d4d4'

const container = useTemplateRef('container')
const card = useTemplateRef('card')
const shapes = shallowRef<GeoJSON.FeatureCollection>()
let map: L.Map
let pins: L.LayerGroup
let areas: L.LayerGroup
let popup: L.Popup
let observer: ResizeObserver

const stats = computed(() =>
  props.options.district_stats.filter((s) => s.property_type === form.property_type && s.province === form.province),
)
const shaded = computed(() => form.province === 'Phnom Penh' && !!shapes.value)

const bins = computed(() => {
  const ranked = stats.value
    .filter((s) => s.listings >= MIN_LISTINGS)
    .sort((a, b) => a.median_price_per_m2 - b.median_price_per_m2)
  const count = Math.min(COLOURS.length, ranked.length)
  const groups: DistrictStat[][] = Array.from({ length: count }, () => [])
  ranked.forEach((s, i) => groups[Math.floor((i * count) / ranked.length)]!.push(s))
  return groups.map((members, i) => ({
    colour: COLOURS[count === 1 ? COLOURS.length - 1 : Math.round((i * (COLOURS.length - 1)) / (count - 1))]!,
    low: members[0]!.median_price_per_m2,
    high: members.at(-1)!.median_price_per_m2,
    members,
  }))
})

function colour(stat?: DistrictStat) {
  return bins.value.find((b) => stat && b.members.includes(stat))?.colour ?? NO_DATA
}

const centre = (): LatLng => DISTRICTS[form.district] ?? PROVINCES[form.province] ?? PROVINCES['Phnom Penh']!

function marker(position: LatLng, text: string, active: boolean) {
  const html = `<span class="pin${active ? ' pin-active' : ''}">${text}</span>`
  return L.marker(position, {
    icon: L.divIcon({ className: '', iconSize: [0, 0], html }),
    zIndexOffset: active ? 1000 : 0,
  })
}

function details(name: string, stat?: DistrictStat) {
  const title = `<strong>${name}</strong> · ${form.property_type}`
  if (!stat || stat.listings < MIN_LISTINGS)
    return `${title}<br><span class="muted">Not enough data${stat ? ` (${stat.listings} listings)` : ''}</span>`
  const row = (label: string, value: string) => `<span class="muted">${label}</span><span>${value}</span>`
  return `${title}<div class="facts">${[
    row('Typical price', `<strong>${usd(stat.median_price_usd)}</strong>`),
    row('Usual range', `${shortUsd(stat.price_p25_usd)} – ${shortUsd(stat.price_p75_usd)}`),
    row('Per m²', usd(stat.median_price_per_m2)),
  ].join('')}</div><span class="muted">Based on ${stat.listings} listings</span>`
}

function drawAreas() {
  const byName = new Map(stats.value.map((s) => [s.district, s]))
  L.geoJSON(shapes.value, {
    style: (feature) => {
      const name = feature!.properties.district as string
      const stat = byName.get(name)
      const selected = name === form.district
      return {
        color: selected ? '#111' : '#fff',
        weight: selected ? 3 : 1.5,
        fillColor: colour(stat),
        fillOpacity: stat && stat.listings >= MIN_LISTINGS ? 0.65 : 0.45,
        dashArray: stat && stat.listings >= MIN_LISTINGS ? undefined : '4 4',
      }
    },
    onEachFeature: (feature, layer) => {
      const name = feature.properties.district as string
      const stat = byName.get(name)
      layer
        .bindTooltip(details(name, stat), { sticky: true, direction: 'top', className: 'district-tip' })
        .on('click', () => (form.district = name))
        .on('mouseover', () => (layer as L.Path).setStyle({ weight: 3, color: '#111' }))
        .on('mouseout', () => name !== form.district && (layer as L.Path).setStyle({ weight: 1.5, color: '#fff' }))
      if (name === form.district) return
      const ok = stat && stat.listings >= MIN_LISTINGS
      const html = `<span class="area-label"><b>${ok ? shortUsd(stat.median_price_usd) : '–'}</b>${name}</span>`
      L.marker(DISTRICTS[name] ?? (layer as L.Polygon).getBounds().getCenter(), {
        icon: L.divIcon({ className: '', iconSize: [0, 0], html }),
        interactive: false,
      }).addTo(areas)
    },
  }).addTo(areas)
}

function drawPins() {
  for (const s of stats.value) {
    const position = DISTRICTS[s.district]
    if (!position || s.district === form.district) continue
    marker(position, s.district, false)
      .bindTooltip(details(s.district, s), { direction: 'top', offset: [0, -32], className: 'district-tip' })
      .on('click', () => (form.district = s.district))
      .addTo(pins)
  }
}

function draw() {
  pins.clearLayers()
  areas.clearLayers()
  popup.remove()
  if (shaded.value) drawAreas()
  else drawPins()
  if (!form.district) return
  marker(centre(), form.district, true).addTo(pins)
  if (props.result) popup.setLatLng(centre()).setContent(card.value!).openOn(map)
}

function focus() {
  const zoom = form.district ? 13 : 12
  const target = map.project(centre(), zoom).subtract([0, props.result ? 70 : 0])
  map.setView(map.unproject(target, zoom), zoom, { animate: false })
}

onMounted(() => {
  map = L.map(container.value!, { zoomControl: false }).setView(centre(), 12)
  L.control.zoom({ position: 'topright' }).addTo(map)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
    maxZoom: 18,
  }).addTo(map)
  areas = L.layerGroup().addTo(map)
  pins = L.layerGroup().addTo(map)
  popup = L.popup({ closeButton: true, closeOnClick: false, autoClose: false, autoPan: false, offset: [0, -34], minWidth: 220, maxWidth: 220 })
  observer = new ResizeObserver(() => {
    map.invalidateSize()
    focus()
  })
  observer.observe(container.value!)
  draw()
  focus()
  fetch(SHAPES_URL)
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText))))
    .then((geo) => (shapes.value = geo))
    .catch(() => {})
})

onBeforeUnmount(() => {
  observer.disconnect()
  map.remove()
})

watch([stats, shapes, () => form.district, () => props.result], draw, { flush: 'post' })
watch([() => form.province, () => form.district, () => props.result], focus, { flush: 'post' })
</script>

<template>
  <div class="relative size-full">
    <div ref="container" class="size-full" role="region" aria-label="Map of the districts" />

    <div class="hidden">
      <div ref="card">
        <div v-if="result" class="p-4">
          <span class="block text-xs font-medium text-neutral-500">Estimated asking price</span>
          <span class="block text-2xl font-bold">{{ usd(result.price_usd) }}</span>
          <span class="block text-sm">{{ usd(result.price_per_m2) }} per m²</span>
          <span class="mt-1 block text-xs text-neutral-500">{{ form.property_type }} in {{ form.district }}</span>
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
.area-label {
  position: absolute;
  translate: -50% -50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  white-space: nowrap;
  font-size: 0.7rem;
  line-height: 1.15;
  color: #111;
  text-shadow: 0 0 3px white, 0 0 3px white, 0 0 3px white;
}
.area-label b {
  font-size: 0.85rem;
}
.district-tip {
  border-radius: 4px;
  padding: 0.5rem 0.65rem;
  font-size: 0.8rem;
  line-height: 1.5;
}
.district-tip .muted {
  color: #737373;
}
.district-tip .facts {
  display: grid;
  grid-template-columns: auto auto;
  column-gap: 1rem;
  margin: 0.25rem 0;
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
