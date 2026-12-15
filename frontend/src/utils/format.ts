import type { Decimal, QuoteStatus, RoofType } from '@/api/types'

const usd = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' })
const usdWhole = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
  maximumFractionDigits: 0,
})
const num = new Intl.NumberFormat('en-US')
const dateFmt = new Intl.DateTimeFormat('en-US', { dateStyle: 'medium' })

// Decimals arrive as exact strings; Number() here is for display only, never for arithmetic.
export const formatMoney = (v: Decimal) => usd.format(Number(v))
export const formatMoneyWhole = (v: Decimal) => usdWhole.format(Number(v))
export const formatPricePerWatt = (v: Decimal) => `${usd.format(Number(v))}/W`
export const formatKw = (v: Decimal) => `${num.format(Number(v))} kW`
export const formatNumber = (v: number) => num.format(v)
export const formatDate = (iso: string) => dateFmt.format(new Date(iso))

export const ROOF_TYPES: { value: RoofType; label: string }[] = [
  { value: 'asphalt_shingle', label: 'Asphalt shingle' },
  { value: 'metal', label: 'Metal' },
  { value: 'tile', label: 'Tile' },
  { value: 'flat', label: 'Flat' },
]

export const roofLabel = (v: RoofType) => ROOF_TYPES.find((r) => r.value === v)?.label ?? v

export const QUOTE_STATUS_LABEL: Record<QuoteStatus, string> = {
  pending: 'Pending',
  accepted: 'Accepted',
  declined: 'Declined',
  withdrawn: 'Withdrawn',
}

export function errorMessage(e: unknown): string {
  return e instanceof Error ? e.message : 'Something went wrong.'
}
