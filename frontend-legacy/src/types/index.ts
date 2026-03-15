export interface LatLng {
  lat: number
  lng: number
}

export interface Alert {
  id: number
  priority_tier: 1 | 2 | 3
  category: string
  issue: string
  location: string
  coordinates?: LatLng
  detection_date: string
  resolved: boolean
  confidence?: number
  impact_assessment?: string
  recommended_actions?: string[]
  size_hectares?: number
  growth_direction?: string
  affected_assets?: {
    type: string
    name: string
    distance_meters: number
    population_affected?: number
    recommendation: string
  }[]
}

export interface HealthScores {
  operational: number
  financial: number
  risk: number
  overall: number
}

export interface TopAction {
  id: string
  priority: 'critical' | 'high' | 'medium' | 'low'
  title: string
  description: string
  deadline: string
  options: {
    label: string
    value: string
    recommended?: boolean
  }[]
  cost?: number
}

export interface OrganizationSummary {
  org_id: number
  org_name: string
  health_scores: HealthScores
  status: 'healthy' | 'warning' | 'critical' | 'emergency'
  rank?: number
}

export interface BudgetItem {
  org_id: number
  org_name: string
  total_budget: number
  consumed: number
  consumed_pct: number
  expected_pct: number
  variance: number
  status: 'on_track' | 'overspending' | 'underspending'
}

export type UserRole = 'executive' | 'ministry' | 'admin'

export interface User {
  id: number
  username: string
  role: UserRole
  org_id: number
  org_name: string
}

export const DEMO_USERS = {
  mayor: {
    username: 'mayor@alkhobar.gov.sa',
    password: 'Demo2026!',
    role: 'executive' as UserRole,
  },
  ministry: {
    username: 'ministry@moma.gov.sa',
    password: 'Demo2026!',
    role: 'ministry' as UserRole,
  },
}
