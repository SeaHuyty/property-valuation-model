<script setup lang="ts">
// What pushed the estimate up or down, compared with a typical listing of the same type.
import { computed, ref } from 'vue'
import type { Prediction } from '@/api/api'
import { usd } from '@/format'
import AppIcon from './AppIcon.vue'

const props = defineProps<{ result: Prediction }>()
const open = ref(false)

// the effects that are too small to matter are left out
const shown = computed(() => props.result.factors.filter((f) => Math.abs(f.effect_usd) >= props.result.price_usd * 0.005))
const biggest = computed(() => Math.max(...shown.value.map((f) => Math.abs(f.effect_usd)), 1))
const signed = (value: number) => (value < 0 ? '−' : '+') + usd(Math.abs(value))
</script>

<template>
  <div class="mt-4">
    <button
      type="button"
      class="flex w-full items-center justify-between rounded border border-neutral-200 px-3 py-2 text-left text-xs font-semibold hover:border-black"
      :aria-expanded="open"
      @click="open = !open"
    >
      What affects this price
      <AppIcon name="chevron" class="transition-transform" :class="{ 'rotate-180': open }" />
    </button>
    <div v-show="open" class="pt-2">
    <p class="text-xs text-neutral-500">
      Starting from a {{ result.baseline_label }} at {{ usd(result.baseline_usd) }}:
    </p>
    <ul class="mt-2 space-y-2">
      <li v-for="f in shown" :key="f.name" class="text-xs">
        <div class="flex justify-between gap-2">
          <span class="truncate" :title="`${f.name}: ${f.value}`">
            <span class="font-semibold">{{ f.name }}</span> · {{ f.value }}
          </span>
          <span class="shrink-0 font-semibold">{{ signed(f.effect_usd) }}</span>
        </div>
        <!-- bars grow from the middle: right = adds to the price, left = lowers it -->
        <div class="relative mt-1 h-1.5 bg-neutral-100">
          <div class="absolute inset-y-0 left-1/2 w-px bg-neutral-400" />
          <div
            class="absolute inset-y-0"
            :class="f.effect_usd < 0 ? 'right-1/2 bg-neutral-400' : 'left-1/2 bg-black'"
            :style="{ width: `${(Math.abs(f.effect_usd) / biggest) * 50}%` }"
          />
        </div>
      </li>
    </ul>
    <p v-if="!shown.length" class="mt-2 text-xs text-neutral-500">Your property is close to a typical one.</p>
    <p class="mt-2 text-xs text-neutral-500">
      Each effect is the model's own view; together they add up to the estimate of {{ usd(result.price_usd) }}.
    </p>
    </div>
  </div>
</template>
