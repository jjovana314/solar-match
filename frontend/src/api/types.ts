export type UserRole = 'homeowner' | 'installer'
export type RoofType = 'asphalt_shingle' | 'metal' | 'tile' | 'flat'
export type ProjectStatus = 'open' | 'closed'
export type QuoteStatus = 'pending' | 'accepted' | 'declined' | 'withdrawn'
export type QuoteSort = 'total_price' | 'price_per_watt' | 'warranty'

/**
 * Exact decimal amount as sent by the API, e.g. "21000.00". Kept as a string so money is
 * never rounded by JavaScript floats; convert only for display (see utils/format.ts).
 */
export type Decimal = string

export interface User {
  id: number
  email: string
  full_name: string
  role: UserRole
  company_name: string | null
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: User
}

export type RegisterPayload = {
  email: string
  password: string
  full_name: string
} & (
  | { role: 'homeowner' } // the API refuses company_name for homeowners
  | { role: 'installer'; company_name: string }
)

export interface ProjectPayload {
  street_address: string
  zip_code: string
  state: string
  monthly_bill: Decimal
  roof_type: RoofType
  note?: string | null
}

interface ProjectBase {
  id: number
  zip_code: string
  state: string
  monthly_bill: Decimal
  roof_type: RoofType
  note: string | null
  status: ProjectStatus
  created_at: string
}

/** Homeowner's own project. */
export interface Project extends ProjectBase {
  street_address: string
  quote_count: number
  accepted_quote_id: number | null
}

/** Installer's view: address and contact only present once their quote is accepted. */
export interface InstallerProject extends ProjectBase {
  street_address: string | null
  homeowner_name: string | null
  homeowner_email: string | null
  my_quote_count: number
}

export interface QuotePayload {
  system_size_kw: Decimal
  total_price: Decimal
  panel_manufacturer: string
  panel_count: number
  warranty_years: number
  annual_production_kwh: number
  message?: string | null
}

export interface Quote extends Required<QuotePayload> {
  id: number
  project_id: number
  price_per_watt: Decimal // computed by the backend, 2 decimals
  status: QuoteStatus
  created_at: string
  updated_at: string
}

export interface HomeownerQuote extends Quote {
  installer_company: string
}

export interface InstallerQuote extends Quote {
  project: InstallerProject
}

/** A US state as served by GET /reference/us-states (the backend owns this list). */
export interface UsState {
  code: string
  name: string
}
