<script setup lang="ts">
// Our own drawings, one per property type. The listing data has no photos.
import { computed } from 'vue'

const props = defineProps<{ type: string }>()

type Block = { x: number; w: number; h: number; wall: string; roof?: string; cols: number; rows: number }

const GROUND = 100

const buildings: Record<string, Block[]> = {
  Condo: [
    { x: 46, w: 44, h: 76, wall: '#4c7fd6', cols: 3, rows: 6 },
    { x: 92, w: 36, h: 58, wall: '#f4a259', cols: 2, rows: 4 },
  ],
  Flat: [{ x: 45, w: 70, h: 56, wall: '#e76f51', cols: 4, rows: 3 }],
  House: [{ x: 48, w: 64, h: 40, wall: '#ffd9a0', roof: '#d1495b', cols: 2, rows: 1 }],
  'Link House': [
    { x: 23, w: 38, h: 40, wall: '#ffd9a0', roof: '#d1495b', cols: 1, rows: 1 },
    { x: 61, w: 38, h: 40, wall: '#a8dadc', roof: '#457b9d', cols: 1, rows: 1 },
    { x: 99, w: 38, h: 40, wall: '#f7c5cc', roof: '#b5656f', cols: 1, rows: 1 },
  ],
  Shophouse: [
    { x: 33, w: 46, h: 62, wall: '#f4c95d', cols: 2, rows: 3 },
    { x: 81, w: 46, h: 62, wall: '#7fb7a4', cols: 2, rows: 3 },
  ],
  'Twin Villa': [
    { x: 27, w: 52, h: 46, wall: '#fbf0dc', roof: '#e07a3f', cols: 2, rows: 2 },
    { x: 81, w: 52, h: 46, wall: '#fbf0dc', roof: '#e07a3f', cols: 2, rows: 2 },
  ],
  Villa: [
    { x: 30, w: 62, h: 52, wall: '#fbf0dc', roof: '#c8553d', cols: 3, rows: 2 },
    { x: 92, w: 40, h: 34, wall: '#f2e2c4', roof: '#c8553d', cols: 2, rows: 1 },
  ],
}

const blocks = computed(() => buildings[props.type] ?? buildings.House!)

// windows spread evenly over the wall, leaving the bottom for the door
function windows(b: Block) {
  const cellW = b.w / b.cols
  const cellH = (b.h - 16) / b.rows
  return Array.from({ length: b.cols * b.rows }, (_, i) => ({
    x: b.x + (i % b.cols) * cellW + cellW * 0.22,
    y: GROUND - b.h + 4 + Math.floor(i / b.cols) * cellH + cellH * 0.18,
    w: cellW * 0.56,
    h: cellH * 0.6,
  }))
}
</script>

<template>
  <svg class="grayscale" viewBox="0 0 160 112" preserveAspectRatio="xMidYMax meet" role="img" :aria-label="`Drawing of a ${type}`">
    <!-- sky and ground run past the viewBox to fill any width -->
    <rect x="-200" y="-100" width="560" height="212" fill="#cfe9fb" />
    <circle cx="138" cy="20" r="10" fill="#ffd166" />
    <path d="M10 28q5-9 14-4 8-6 14 2 9 0 8 7H12q-5-1-2-5z" fill="#fff" opacity="0.85" />
    <rect x="-200" y="100" width="560" height="60" fill="#8ac27a" />

    <g v-for="(b, i) in blocks" :key="i">
      <path v-if="b.roof" :d="`M${b.x - 3} ${GROUND - b.h}L${b.x + b.w / 2} ${GROUND - b.h - 20}L${b.x + b.w + 3} ${GROUND - b.h}Z`" :fill="b.roof" />
      <rect v-else :x="b.x - 2" :y="GROUND - b.h - 4" :width="b.w + 4" height="4" fill="#33415c" />
      <rect :x="b.x" :y="GROUND - b.h" :width="b.w" :height="b.h" :fill="b.wall" />
      <rect v-for="(w, j) in windows(b)" :key="j" :x="w.x" :y="w.y" :width="w.w" :height="w.h" rx="1" fill="#2f5d8a" opacity="0.8" />
      <rect :x="b.x + b.w / 2 - 5" :y="GROUND - 12" width="10" height="12" rx="1" fill="#6b4a3a" />
    </g>

    <g fill="#4f9d69">
      <circle cx="14" cy="88" r="9" />
      <circle cx="148" cy="91" r="7" />
    </g>
    <path d="M14 94v7M148 95v6" stroke="#6b4a3a" stroke-width="2" />
  </svg>
</template>
