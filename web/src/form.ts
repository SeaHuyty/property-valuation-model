import { reactive, watch } from 'vue'
import type { PropertyInput } from '@/api/api'

type OptionalNumber = number | '' | null

export const form = reactive({
  property_type: 'House',
  province: 'Phnom Penh',
  district: '',
  commune: 'Unknown',
  borey_name: '',
  title_deed: 'Unknown',
  area_m2: '' as OptionalNumber,
  land_width_m: '' as OptionalNumber,
  land_length_m: '' as OptionalNumber,
  floor_level: '' as OptionalNumber,
  bedrooms: null as OptionalNumber,
  bathrooms: null as OptionalNumber,
  has_gym: false,
  has_lift: false,
  has_parking: false,
  has_pool: false,
  has_sauna: false,
  on_main_road: false,
})

watch(() => form.province, () => (form.district = ''), { flush: 'sync' })
watch(() => form.district, () => (form.commune = 'Unknown'), { flush: 'sync' })

export function toInput(): PropertyInput {
  const isCondo = form.property_type === 'Condo'
  const optional = (value: OptionalNumber) => (typeof value === 'number' ? value : undefined)
  return {
    ...form,
    borey_name: form.borey_name.trim() || 'No Borey',
    area_m2: Number(form.area_m2),
    bedrooms: optional(form.bedrooms),
    bathrooms: optional(form.bathrooms),
    floor_level: isCondo ? optional(form.floor_level) : undefined,
    land_width_m: isCondo ? undefined : optional(form.land_width_m),
    land_length_m: isCondo ? undefined : optional(form.land_length_m),
  }
}

watch(
  () => form.property_type,
  (type) => {
    if (type !== 'Condo') form.has_gym = form.has_lift = form.has_sauna = false
  },
  { flush: 'sync' },
)
