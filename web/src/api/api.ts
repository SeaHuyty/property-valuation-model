// Types and calls for the backend. Mirrors server/app/schemas/schema.py.
const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export interface DistrictStat {
  property_type: string
  province: string
  district: string
  median_price_per_m2: number
  listings: number
}

export interface Options {
  property_types: string[]
  title_deeds: string[]
  boreys: string[]
  locations: Record<string, Record<string, string[]>> // province -> district -> communes
  min_area_m2: Record<string, number>
  district_stats: DistrictStat[]
}

export interface PropertyInput {
  property_type: string
  province: string
  district: string
  commune: string
  borey_name: string
  title_deed: string
  area_m2: number
  land_width_m?: number
  land_length_m?: number
  floor_level?: number
  bedrooms?: number
  bathrooms?: number
  has_gym: boolean
  has_lift: boolean
  has_parking: boolean
  has_pool: boolean
  has_sauna: boolean
  on_main_road: boolean
}

export interface Comparable {
  property_type: string
  district: string
  commune: string
  borey_name: string
  area_m2: number
  bedrooms: number | null
  bathrooms: number | null
  price_usd: number
  price_per_m2: number
  url?: string | null // the listing on the site it came from
  image_url?: string | null
  image_urls?: string[]
  similarity?: number | null // photo search only: 0-1
}

export interface Factor {
  name: string
  value: string
  effect_usd: number // compared with a typical listing of the same type
}

export interface Prediction {
  price_usd: number
  price_low_usd: number
  price_high_usd: number
  range_coverage: number
  price_per_m2: number
  area_type: 'floor' | 'land'
  warnings: string[]
  baseline_usd: number
  baseline_label: string
  factors: Factor[]
  comparables: Comparable[]
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_URL}${path}`, init)
  } catch {
    throw new Error(`Cannot reach the server at ${API_URL}. Is the backend running?`)
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = body?.detail
    // our own checks send a string, FastAPI's field validation sends a list
    const message = Array.isArray(detail)
      ? detail.map((d) => `${d.loc.at(-1)}: ${d.msg}`).join('; ')
      : detail
    throw new Error(message ?? `Request failed (${response.status})`)
  }
  return response.json()
}

export const getOptions = () => request<Options>('/api/options')

export const predict = (input: PropertyInput) =>
  request<Prediction>('/api/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  })

export interface TypeGuess {
  property_type: string
  probability: number
}

export interface ImageAnalysis {
  type_guesses: TypeGuess[] // most likely first
  similar: Comparable[] // listings whose photos look like the upload
}

export const analyzeImage = (file: File) => {
  const body = new FormData()
  body.append('file', file)
  return request<ImageAnalysis>('/api/analyze-image', { method: 'POST', body })
}
