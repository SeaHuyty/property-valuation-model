// The photo the user uploaded and what the server read from it. Shared by the upload box and the results.
import { shallowRef } from 'vue'
import type { ImageAnalysis } from '@/api/api'

export const photoAnalysis = shallowRef<ImageAnalysis>()
