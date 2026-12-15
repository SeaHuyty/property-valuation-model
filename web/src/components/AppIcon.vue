<script setup lang="ts">
// Small line icons, drawn here so the app needs no icon library.
const paths: Record<string, string> = {
  Condo: 'M5 21V4h10v17M15 9h4v12M3 21h18M8 8h1M11 8h1M8 12h1M11 12h1M8 16h1M11 16h1',
  Flat: 'M4 21V6h16v15M2 21h20M8 10h2M14 10h2M8 15h2M14 15h2',
  House: 'M3 11l9-7 9 7M5 10v11h14V10M10 21v-6h4v6',
  'Link House': 'M2 12l5-5 5 5 5-5 5 5M4 11v10h16V11M12 12v9',
  Shophouse: 'M4 10V4h16v6M3 10h18M5 10v11h14V10M9 21v-6h6v6M8 7h2M14 7h2',
  'Twin Villa': 'M2 11l5-5 5 5 5-5 5 5M4 10v11h16V10M7 21v-4h2v4M15 21v-4h2v4',
  Villa: 'M2 12l7-6 7 6M4 11v10h10V11M14 13h7v8h-7M8 21v-5h3v5M17 16h1',
  bed: 'M3 19V6M3 15h18v4M21 15v-3a3 3 0 0 0-3-3h-7v6M7 12a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3',
  bath: 'M4 12h16v3a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zM6 12V6a2 2 0 0 1 4 0M7 19l-1 2M17 19l1 2',
  area: 'M4 4h16v16H4zM8 16l8-8M8 12v4h4M12 8h4v4',
  map: 'M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2zM9 4v14M15 6v14',
  grid: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z',
  panel: 'M4 5h16v14H4zM9 5v14',
  chevron: 'M6 9l6 6 6-6',
  close: 'M6 6l12 12M18 6L6 18',
  alert:'M12 4l9 16H3zM12 10v4M12 17.5v.01',
}

defineProps<{ name: string }>()
</script>

<template>
  <svg
    class="size-4 shrink-0"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.7"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path :d="paths[name] ?? paths.House" />
  </svg>
</template>
