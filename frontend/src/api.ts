export const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api'

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: 'include',
    headers: { ...(init.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), ...init.headers },
  })
  if (!response.ok) {
    const body = await response.json().catch(() => ({})) as { detail?: string }
    throw new Error(body.detail || `Request failed (${response.status})`)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export const post = <T>(path: string, body?: unknown) => api<T>(path, {
  method: 'POST', body: body === undefined ? undefined : JSON.stringify(body),
})

export type Scholarship = {
  scholarship_id: string; name: string; provider_name: string; provider_type: string; description: string;
  education_levels: string[]; eligible_states: string[]; courses_streams: string[]; target_categories: string[];
  amount_benefits?: string | null; start_date?: string | null; closing_date?: string | null;
  last_verified_date?: string | null; eligibility_summary: string; official_source_url?: string | null;
  application_url?: string | null; is_synthetic: boolean; is_active: boolean;
  criteria?: Array<{ field_name: string; criterion_label: string; operator: string; expected_value: unknown; unit?: string; is_mandatory: boolean; explanation_template?: string | null }>;
  required_documents?: Array<{ doc_type: string; doc_label: string; description?: string | null; is_mandatory: boolean }>;
}

export const PROVIDER_LABELS: Record<string, string> = {
  CENTRAL_GOVERNMENT: 'Central Government',
  STATE_GOVERNMENT: 'State Government',
  PRIVATE: 'Private',
  EDUCATIONAL_INSTITUTION: 'Educational Institution (Sponsor)',
}

export function formatProviderType(value: string): string {
  return PROVIDER_LABELS[value] || value.replaceAll('_', ' ')
}
