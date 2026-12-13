// Compares a seller's asking price with the estimate and its likely range.
import type { Prediction } from '@/api/api'
import { usd } from '@/format'

export interface Verdict {
  title: string
  detail: string
}

const CLOSE = 0.1 // within 10% of the estimate counts as close to it

export function checkPrice(asking: number, result: Prediction): Verdict | undefined {
  if (!(asking >= 1000)) return undefined // still typing, or not a property price

  const difference = asking / result.price_usd - 1
  const percent = Math.round(Math.abs(difference) * 100)
  const gap = `${usd(Math.abs(asking - result.price_usd))} (${percent}%) ${difference < 0 ? 'below' : 'above'} the estimate.`

  if (asking < result.price_low_usd)
    return {
      title: 'Unusually low',
      detail: `${gap} It could be a bargain, but check the title deed and condition first.`,
    }
  if (asking > result.price_high_usd)
    return {
      title: 'Unusually high',
      detail: `${gap} Ask the seller what justifies it.`,
    }
  if (Math.abs(difference) <= CLOSE)
    return { title: 'Fair price', detail: gap }
  return difference < 0
    ? { title: 'Lower than expected', detail: `${gap} Still within the likely range.` }
    : { title: 'Higher than expected', detail: `${gap} Still within the likely range, so try negotiating.` }
}
