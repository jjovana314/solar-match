import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import type { HomeownerQuote } from '@/api/types'
import AcceptQuoteDialog from '@/components/AcceptQuoteDialog.vue'

const QUOTE: HomeownerQuote = {
  id: 7,
  project_id: 1,
  installer_company: 'SunHarbor Energy',
  system_size_kw: '7.50',
  total_price: '21000.00',
  price_per_watt: '2.80',
  panel_manufacturer: 'Qcells',
  panel_count: 19,
  warranty_years: 30,
  annual_production_kwh: 11000,
  message: null,
  status: 'pending',
  created_at: '2026-12-15T10:00:00Z',
  updated_at: '2026-12-15T10:00:00Z',
}

const mountDialog = (quote: HomeownerQuote) =>
  mount(AcceptQuoteDialog, { props: { quote, othersToDecline: 2, busy: false, error: null } })

describe('AcceptQuoteDialog', () => {
  it('summarises the quote and what accepting does, then confirms', async () => {
    const wrapper = mountDialog(QUOTE)
    const text = wrapper.text()

    expect(text).toContain('SunHarbor Energy')
    expect(text).toContain('$2.80/W')
    expect(text).toContain('The other 2 pending quotes will be declined.')

    const accept = wrapper.findAll('button').find((b) => b.text() === 'Accept for $21,000')!
    await accept.trigger('click')
    expect(wrapper.emitted('confirm')).toHaveLength(1)
  })

  it('cannot accept a quote that is no longer pending', async () => {
    const wrapper = mountDialog({ ...QUOTE, status: 'withdrawn' })

    expect(wrapper.findAll('button').some((b) => b.text().startsWith('Accept for'))).toBe(false)
    await wrapper
      .findAll('button')
      .find((b) => b.text() === 'Close')!
      .trigger('click')
    expect(wrapper.emitted('close')).toHaveLength(1)
  })
})
