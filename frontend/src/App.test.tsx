import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider } from './auth'
import App from './App'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const mockJson = (data: unknown, status = 200) =>
  Promise.resolve({ ok: status < 400, status, json: async () => data } as Response)

describe('authentication routes', () => {
  it('shows a validated sign-in form', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('unauthenticated')))
    render(<MemoryRouter initialEntries={['/login']}><AuthProvider><App /></AuthProvider></MemoryRouter>)
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
    expect(screen.getByLabelText('Email address')).toHaveAttribute('type', 'email')
    expect(screen.getByLabelText('Password')).toHaveAttribute('minLength', '8')
  })

  it('offers registration and confirms a new password', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('unauthenticated')))
    render(<MemoryRouter initialEntries={['/register']}><AuthProvider><App /></AuthProvider></MemoryRouter>)
    expect(await screen.findByRole('heading', { name: 'Create your account' })).toBeInTheDocument()
    expect(screen.getByLabelText('Confirm password')).toBeRequired()
    expect(screen.getByRole('button', { name: /create account/i })).toBeInTheDocument()
  })

  it('redirects unauthenticated visitors from protected routes', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('unauthenticated')))
    render(<MemoryRouter initialEntries={['/dashboard']}><AuthProvider><App /></AuthProvider></MemoryRouter>)
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
  })
})

describe('authenticated workspace flows', () => {
  it('renders synthetic badges and filters in explorer', async () => {
    const sample = [{
      scholarship_id: 'SYN-CENT-001',
      name: '[SAMPLE] National Merit Scholarship',
      provider_name: 'Synthetic Ministry',
      provider_type: 'CENTRAL_GOVERNMENT',
      description: 'Sample record.',
      education_levels: ['Undergraduate'],
      eligible_states: ['ALL'],
      courses_streams: ['ALL'],
      target_categories: ['ALL'],
      eligibility_summary: 'Test summary.',
      is_synthetic: true,
      is_active: true,
    }]
    vi.stubGlobal('fetch', vi.fn((url: string) => {
      if (url.endsWith('/auth/me')) return mockJson({ email: 's@example.com', role: 'Student' })
      if (url.includes('/scholarships/options')) return mockJson({
        provider_types: ['CENTRAL_GOVERNMENT'], education_levels: ['Undergraduate'],
        states: ['Maharashtra'], courses_streams: ['Engineering'], categories: ['OBC'],
      })
      if (url.includes('/scholarships')) return mockJson(sample)
      return mockJson({})
    }))
    render(<MemoryRouter initialEntries={['/scholarships']}><AuthProvider><App /></AuthProvider></MemoryRouter>)
    expect(await screen.findByText('[SAMPLE] National Merit Scholarship')).toBeInTheDocument()
    expect(screen.getByText('SAMPLE / SYNTHETIC')).toBeInTheDocument()
    expect(screen.getByLabelText('Provider type')).toBeInTheDocument()
    expect(screen.getByLabelText('Course or stream')).toBeInTheDocument()
    expect(screen.getByLabelText('Target category')).toBeInTheDocument()
  })

  it('allows submitting blank mandatory fields for NEEDS_REVIEW in eligibility checker', async () => {
    const user = userEvent.setup()
    const detail = {
      scholarship_id: 'SYN-CENT-001',
      name: '[SAMPLE] Merit',
      provider_name: 'Synthetic Provider',
      provider_type: 'CENTRAL_GOVERNMENT',
      description: 'Sample.',
      education_levels: ['Undergraduate'],
      eligible_states: ['ALL'],
      courses_streams: ['ALL'],
      target_categories: ['ALL'],
      eligibility_summary: 'Marks >= 60%',
      is_synthetic: true,
      is_active: true,
      criteria: [{ field_name: 'marks_percentage', criterion_label: 'Minimum Percentage', operator: 'gte', expected_value: 60, unit: '%', is_mandatory: true }],
    }
    vi.stubGlobal('fetch', vi.fn((url: string) => {
      if (url.endsWith('/auth/me')) return mockJson({ email: 's@example.com', role: 'Student' })
      if (url.includes('/scholarships/SYN-CENT-001')) return mockJson(detail)
      if (url.includes('/scholarships')) return mockJson([detail])
      if (url.endsWith('/eligibility/assess')) return mockJson({
        overall_status: 'NEEDS_REVIEW',
        summary_message: 'Missing mandatory field.',
        criterion_results: [{ field_name: 'marks_percentage', criterion_label: 'Minimum Percentage', status: 'UNKNOWN', expected_value_display: '>= 60 %', student_value_display: 'Not provided', reason: 'Not provided.' }],
      })
      return mockJson({})
    }))
    render(<MemoryRouter initialEntries={['/eligibility?scholarship=SYN-CENT-001']}><AuthProvider><App /></AuthProvider></MemoryRouter>)
    const btn = await screen.findByRole('button', { name: /evaluate eligibility/i })
    await user.click(btn)
    expect(await screen.findByRole('heading', { name: 'NEEDS REVIEW' })).toBeInTheDocument()
    expect(screen.getByText('UNKNOWN')).toBeInTheDocument()
  })

  it('shows offline Ollama notice cleanly in assistant', async () => {
    vi.stubGlobal('fetch', vi.fn((url: string) => {
      if (url.endsWith('/auth/me')) return mockJson({ email: 's@example.com', role: 'Student' })
      if (url.endsWith('/assistant/health')) return mockJson({
        available: false, model_installed: false, message: 'Ollama is not reachable at http://localhost:11434.',
      })
      if (url.includes('/scholarships')) return mockJson([])
      return mockJson({})
    }))
    render(<MemoryRouter initialEntries={['/assistant']}><AuthProvider><App /></AuthProvider></MemoryRouter>)
    expect(await screen.findByText(/Ollama is not reachable/i)).toBeInTheDocument()
  })

  it('toggles sidebar open and closed on click', async () => {
    const user = userEvent.setup()
    vi.stubGlobal('fetch', vi.fn((url: string) => {
      if (url.endsWith('/auth/me')) return mockJson({ email: 's@example.com', role: 'Student' })
      if (url.includes('/scholarships')) return mockJson([])
      return mockJson({})
    }))
    render(<MemoryRouter initialEntries={['/dashboard']}><AuthProvider><App /></AuthProvider></MemoryRouter>)
    const toggle = await screen.findByRole('button', { name: 'Collapse sidebar' })
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    await user.click(toggle)
    const expandBtn = screen.getByRole('button', { name: 'Expand sidebar' })
    expect(expandBtn).toHaveAttribute('aria-expanded', 'false')
    await user.click(expandBtn)
    expect(screen.getByRole('button', { name: 'Collapse sidebar' })).toHaveAttribute('aria-expanded', 'true')
  })
})
