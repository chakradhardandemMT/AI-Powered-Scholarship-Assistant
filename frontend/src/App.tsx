import { FormEvent, useEffect, useState } from 'react'
import { Link, Navigate, Outlet, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom'
import { ArrowRight, BookOpen, Bot, CircleHelp, FileCheck2, FileDown, FileSearch, GraduationCap, LayoutDashboard, LogOut, PanelLeftClose, PanelLeftOpen, Search, ShieldCheck } from 'lucide-react'
import { api, API_BASE, formatProviderType, post, Scholarship } from './api'
import { useAuth } from './auth'

function Brand() {
  return <div className="brand"><img src="https://mms.businesswire.com/media/20240814201654/en/2215825/23/MOURI_Tech_Logo_2024%5B31%5D.jpg" alt="MOURI Tech" /><div><b>AI-Powered</b><span>Scholarship Assistant</span></div></div>
}

function Protected() {
  const { user, loading, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [collapsed, setCollapsed] = useState(false)
  if (loading) return <div className="center-screen"><span className="spinner" />Loading your session…</div>
  if (!user) return <Navigate to="/login" replace />
  const links = [
    ['/dashboard', 'Dashboard', LayoutDashboard], ['/scholarships', 'Explore scholarships', Search],
    ['/eligibility', 'Eligibility checker', ShieldCheck], ['/documents', 'Document analyzer', FileSearch],
    ['/assistant', 'AI assistant', Bot], ['/report', 'Assessment report', FileDown],
  ] as const
  return <div className={`shell ${collapsed ? 'sidebar-collapsed' : ''}`}><aside className="sidebar">
    <div className="sidebar-header">
      <Brand />
      <button
        type="button"
        className="sidebar-toggle"
        onClick={() => setCollapsed(prev => !prev)}
        aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        aria-expanded={!collapsed}
        title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
      >
        {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
      </button>
    </div>
    <div className="nav-label">WORKSPACE</div>
    {links.map(([href, label, Icon]) => <Link key={href} className={`nav-link ${location.pathname.startsWith(href) ? 'active' : ''}`} to={href} title={label}><Icon size={18} /><span className="nav-text">{label}</span></Link>)}
    <div className="sidebar-bottom"><div className="user-chip" title={user.email}><span className="avatar">{user.email[0].toUpperCase()}</span><div className="user-meta"><b>Student</b><small>{user.email}</small></div></div><button className="logout" title="Sign out" onClick={async () => { await logout(); navigate('/login') }}><LogOut size={17} /><span className="nav-text">Sign out</span></button></div>
  </aside><main className="main"><Outlet /></main></div>
}

function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [show, setShow] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  if (user) return <Navigate to="/dashboard" replace />
  async function submit(event: FormEvent) {
    event.preventDefault(); setError('')
    if (mode === 'register' && password !== confirm) { setError('Passwords do not match.'); return }
    setBusy(true)
    try { if (mode === 'login') await login(email, password); else await register(email, password); navigate('/dashboard') }
    catch (err) { setError(err instanceof Error ? err.message : 'Unable to continue.') }
    finally { setBusy(false) }
  }
  return <div className="auth-page"><div className="auth-photo"><div className="photo-overlay"><div className="photo-kicker">YOUR NEXT CHAPTER STARTS HERE</div><h1>Opportunity<br />should be within<br /><em>everyone’s reach.</em></h1><p>Discover funding opportunities and make your education goals more achievable.</p></div><span className="photo-footer">MOURI Tech · AI-Powered Scholarship Assistant</span></div>
    <section className="auth-panel"><div className="auth-card"><Brand /><div className="auth-heading"><span className="eyebrow">STUDENT WORKSPACE</span><h2>{mode === 'login' ? 'Welcome back' : 'Create your account'}</h2><p>{mode === 'login' ? 'Sign in to continue your scholarship journey.' : 'Register to explore scholarship opportunities.'}</p></div>
      <form onSubmit={submit} className="form-stack"><label>Email address<input autoComplete="email" type="email" required value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com" /></label>
        <label>Password<div className="password-input"><input autoComplete={mode === 'login' ? 'current-password' : 'new-password'} type={show ? 'text' : 'password'} minLength={8} required value={password} onChange={e => setPassword(e.target.value)} placeholder="At least 8 characters" /><button type="button" className="text-button" onClick={() => setShow(!show)}>{show ? 'Hide' : 'Show'}</button></div></label>
        {mode === 'register' && <label>Confirm password<input autoComplete="new-password" type={show ? 'text' : 'password'} minLength={8} required value={confirm} onChange={e => setConfirm(e.target.value)} placeholder="Re-enter your password" /></label>}
        {error && <div className="alert error" role="alert">{error}</div>}<button className="button primary full" disabled={busy}>{busy && <span className="spinner light" />}{busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : 'Create account'}<ArrowRight size={17} /></button>
      </form><div className="auth-switch">{mode === 'login' ? <>New here? <Link to="/register">Create an account</Link></> : <>Already registered? <Link to="/login">Sign in</Link></>}</div>
      <div className="auth-privacy"><ShieldCheck size={16} /> Your account is protected. Documents and assessments remain temporary.</div>
    </div></section></div>
}

function PageTitle({ eyebrow, title, description, action }: { eyebrow: string; title: string; description: string; action?: React.ReactNode }) {
  return <header className="page-title"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action}</header>
}

function Dashboard() {
  const [items, setItems] = useState<Scholarship[]>([])
  const [error, setError] = useState('')
  useEffect(() => { api<Scholarship[]>('/scholarships').then(setItems).catch(err => setError(err instanceof Error ? err.message : 'Could not load catalogue.')) }, [])
  const count = items.length
  return <><PageTitle eyebrow="STUDENT WORKSPACE" title="Scholarship dashboard" description="A clear starting point for finding and evaluating education funding." />
    <div className="welcome-banner"><div><span className="eyebrow light-text">MAKE YOUR NEXT MOVE</span><h2>Find support for your education goals.</h2><p>Explore opportunities, review eligibility criteria, and prepare your documents in one place.</p><Link to="/scholarships" className="button white">Explore scholarships <ArrowRight size={17} /></Link></div><div className="welcome-icon"><GraduationCap size={74} strokeWidth={1.2} /></div></div>
    {error && <div className="alert error" role="alert">{error}</div>}
    <div className="stat-grid"><div className="stat-card"><span className="stat-icon blue"><BookOpen /></span><div><strong>{count}</strong><span>Active catalogue records</span></div></div><div className="stat-card"><span className="stat-icon green"><ShieldCheck /></span><div><strong>Rule based</strong><span>Eligibility assessment</span></div></div><div className="stat-card"><span className="stat-icon gold"><FileCheck2 /></span><div><strong>Private by design</strong><span>Temporary document review</span></div></div></div>
    <div className="section-heading"><div><div className="eyebrow">GET STARTED</div><h2>Your scholarship workflow</h2></div></div><div className="action-grid">
      <ActionCard icon={<Search />} title="Explore scholarships" text="Search and filter the scholarship catalogue." to="/scholarships" number="01" />
      <ActionCard icon={<ShieldCheck />} title="Check eligibility" text="Review each criterion using deterministic rules." to="/eligibility" number="02" />
      <ActionCard icon={<FileSearch />} title="Review documents" text="Analyze PDFs and identify items for follow-up." to="/documents" number="03" />
      <ActionCard icon={<Bot />} title="Ask the assistant" text="Ask questions grounded in catalogue information." to="/assistant" number="04" />
    </div><div className="notice"><CircleHelp size={18} /><span><b>Preliminary guidance only.</b> The scholarship provider makes all official eligibility and award decisions. Sample records are labeled <b>[SAMPLE / SYNTHETIC]</b>.</span></div>
  </>
}

function ActionCard({ icon, title, text, to, number }: { icon: React.ReactNode; title: string; text: string; to: string; number: string }) {
  return <Link to={to} className="action-card"><span className="action-number">{number}</span><span className="action-icon">{icon}</span><h3>{title}</h3><p>{text}</p><span className="action-link">Open workspace <ArrowRight size={16} /></span></Link>
}

function Explorer() {
  const [items, setItems] = useState<Scholarship[]>([])
  const [options, setOptions] = useState<Record<string, string[]>>({})
  const [query, setQuery] = useState('')
  const [provider, setProvider] = useState('')
  const [education, setEducation] = useState('')
  const [state, setState] = useState('')
  const [course, setCourse] = useState('')
  const [category, setCategory] = useState('')
  const [activeOnly, setActiveOnly] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const params = new URLSearchParams()
  if (query.trim()) params.set('query', query.trim()); if (provider) params.set('provider_type', provider)
  if (education) params.set('education_level', education); if (state) params.set('state', state)
  if (course) params.set('course_stream', course); if (category) params.set('category', category)
  params.set('active_only', String(activeOnly))
  const hasFilters = Boolean(query || provider || education || state || course || category || !activeOnly)
  function clearFilters() {
    setQuery(''); setProvider(''); setEducation(''); setState(''); setCourse(''); setCategory(''); setActiveOnly(true)
  }
  useEffect(() => { api<Record<string, string[]>>('/scholarships/options').then(setOptions).catch(() => undefined) }, [])
  useEffect(() => {
    setBusy(true); setError('')
    api<Scholarship[]>(`/scholarships?${params.toString()}`)
      .then(setItems)
      .catch(err => { setItems([]); setError(err instanceof Error ? err.message : 'Unable to load scholarships.') })
      .finally(() => setBusy(false))
  }, [query, provider, education, state, course, category, activeOnly])
  return <><PageTitle eyebrow="OPPORTUNITY CATALOGUE" title="Explore scholarships" description="Search and filter available catalogue records, then review their details." />
    <div className="filter-bar"><label className="search-box"><Search size={18} /><input aria-label="Search scholarships" placeholder="Search by scholarship or provider" value={query} onChange={e => setQuery(e.target.value)} /></label>
      <select aria-label="Provider type" value={provider} onChange={e => setProvider(e.target.value)}><option value="">All provider types</option>{(options.provider_types || []).map(x => <option key={x} value={x}>{formatProviderType(x)}</option>)}</select>
      <select aria-label="Education level" value={education} onChange={e => setEducation(e.target.value)}><option value="">All education levels</option>{(options.education_levels || []).map(x => <option key={x}>{x}</option>)}</select>
      <select aria-label="State or coverage" value={state} onChange={e => setState(e.target.value)}><option value="">All states / coverage</option>{(options.states || []).map(x => <option key={x}>{x}</option>)}</select>
      <select aria-label="Course or stream" value={course} onChange={e => setCourse(e.target.value)}><option value="">All courses / streams</option>{(options.courses_streams || []).map(x => <option key={x}>{x}</option>)}</select>
      <select aria-label="Target category" value={category} onChange={e => setCategory(e.target.value)}><option value="">All categories</option>{(options.categories || []).map(x => <option key={x}>{x}</option>)}</select>
      <label className="active-toggle"><input type="checkbox" checked={activeOnly} onChange={e => setActiveOnly(e.target.checked)} /> Active only</label>
      {hasFilters && <button type="button" className="button secondary clear-filters" onClick={clearFilters}>Clear filters</button>}
    </div>
    {error && <div className="alert error" role="alert">{error}</div>}
    <div className="results-line">{busy ? 'Searching…' : `${items.length} scholarship${items.length === 1 ? '' : 's'} found`}</div>
    <div className="scholarship-grid">{items.map(item => <ScholarshipCard key={item.scholarship_id} item={item} />)}{!busy && items.length === 0 && <div className="empty-state">No scholarships match these filters. Try a broader search.</div>}</div>
  </>
}

function ScholarshipCard({ item }: { item: Scholarship }) {
  return <article className="scholarship-card"><div className="card-topline"><span className="provider-pill">{formatProviderType(item.provider_type)}</span><div className="badge-group">{!item.is_active && <span className="inactive-badge">INACTIVE</span>}{item.is_synthetic && <span className="synthetic-badge">SAMPLE / SYNTHETIC</span>}</div></div><h3>{item.name}</h3><div className="provider-name">{item.provider_name}</div><p>{item.description}</p><div className="tag-row">{item.education_levels.slice(0, 2).map(x => <span key={x}>{x}</span>)}</div><div className="card-footer"><span>{item.amount_benefits || 'Benefits not specified'}</span><Link to={`/scholarships/${item.scholarship_id}`}>View details <ArrowRight size={15} /></Link></div></article>
}

function formatCoverage(values?: string[]) {
  if (!values?.length) return 'Not specified'
  if (values.some(v => v.toUpperCase() === 'ALL')) return 'All / Pan-India'
  return values.join(', ')
}

function ScholarshipDetailPage() {
  const { id = '' } = useParams()
  const [item, setItem] = useState<Scholarship | null>(null)
  const [error, setError] = useState('')
  useEffect(() => { setError(''); setItem(null); api<Scholarship>(`/scholarships/${id}`).then(setItem).catch(err => setError(err.message)) }, [id])
  if (error) return <div className="alert error" role="alert">{error}</div>
  if (!item) return <div className="center-inline"><span className="spinner" />Loading scholarship…</div>
  return <><Link className="back-link" to="/scholarships">← Back to scholarships</Link><PageTitle eyebrow={formatProviderType(item.provider_type)} title={item.name} description={item.provider_name} action={<Link className="button primary" to={`/eligibility?scholarship=${item.scholarship_id}`}>Check eligibility <ArrowRight size={16} /></Link>} />
    {item.is_synthetic && <div className="alert sample-alert"><b>[SAMPLE / SYNTHETIC]</b> Development example only. This is not a real scholarship record or official provider claim.</div>}
    <div className="detail-meta"><div><span>Status</span><b>{item.is_active ? 'Active' : 'Inactive'}</b></div><div><span>Start Date</span><b>{item.start_date || 'Not specified'}</b></div><div><span>Closing Date</span><b>{item.closing_date || 'Not specified'}</b></div><div><span>Last Verified</span><b>{item.last_verified_date || 'Not specified'}</b></div></div>
    <div className="detail-layout"><section className="panel"><h2>About this opportunity</h2><p>{item.description}</p><h3>Eligibility overview</h3><p>{item.eligibility_summary}</p><h3>Benefits</h3><p>{item.amount_benefits || 'Not specified'}</p>
      <h3>Coverage &amp; Streams</h3><div className="detail-kv"><div><span>Education levels</span><b>{formatCoverage(item.education_levels)}</b></div><div><span>Eligible states</span><b>{formatCoverage(item.eligible_states)}</b></div><div><span>Courses / streams</span><b>{formatCoverage(item.courses_streams)}</b></div><div><span>Target categories</span><b>{formatCoverage(item.target_categories)}</b></div></div>
      <h3>Structured eligibility criteria</h3>
      {item.criteria && item.criteria.length > 0 ? <div className="criteria-table">{item.criteria.map((c, idx) => <div className="criterion-row" key={`${c.field_name}-${idx}`}><span className={`status-dot ${c.is_mandatory ? 'unknown' : 'matched'}`} /><b>{c.criterion_label}</b><span className="criterion-status">{c.is_mandatory ? 'Mandatory' : 'Optional'}</span><small>{c.explanation_template || `${c.operator} ${JSON.stringify(c.expected_value)} ${c.unit || ''}`}</small></div>)}</div> : <p className="muted">No structured eligibility criteria are configured. Manual review against the official source is required.</p>}
    </section>
    <aside className="panel"><h2>Required documents</h2>{(item.required_documents || []).length > 0 ? (item.required_documents || []).map(doc => <div className="document-row" key={doc.doc_label}><FileCheck2 size={17} /><span>{doc.doc_label}</span><small>{doc.is_mandatory ? 'Required' : 'Optional'}</small></div>) : <p className="muted">Required document list not specified.</p>}
      <h3>Official information</h3>
      <p className="muted">{item.official_source_url ? (item.is_synthetic ? 'Placeholder synthetic URL only (not a live official site).' : 'Check the listed official source carefully before relying on any dates or rules.') : 'Official source URL: Not specified.'}</p>
      {item.official_source_url && <a className="external-link" href={item.official_source_url} target="_blank" rel="noreferrer">{item.is_synthetic ? 'Placeholder synthetic URL ↗' : 'Open official source website ↗'}</a>}
      <p className="muted" style={{ marginTop: 10 }}>{item.application_url ? '' : 'Application URL: Not specified.'}</p>
      {item.application_url && <a className="external-link" href={item.application_url} target="_blank" rel="noreferrer">{item.is_synthetic ? 'Placeholder application link ↗' : 'Go to application portal ↗'}</a>}
      <h3>Next steps</h3>
      <div className="action-stack"><Link className="button primary full" to={`/eligibility?scholarship=${item.scholarship_id}`}>Check eligibility <ArrowRight size={15} /></Link><Link className="button secondary full" to={`/documents?scholarship=${item.scholarship_id}`}>Analyze documents</Link><Link className="button secondary full" to={`/assistant?scholarship=${item.scholarship_id}`}>Ask AI assistant</Link></div>
    </aside></div>
  </>
}

const enumOptions: Record<string, string[]> = {
  education_level: ['Class 10 / Secondary', 'Class 11-12 / Higher Secondary', 'Diploma', 'Undergraduate', 'Postgraduate', 'PhD / Doctoral'],
  domicile_state: [
    'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh', 'Goa', 'Gujarat', 'Haryana',
    'Himachal Pradesh', 'Jharkhand', 'Karnataka', 'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Manipur',
    'Meghalaya', 'Mizoram', 'Nagaland', 'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu', 'Telangana',
    'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal', 'Andaman and Nicobar Islands', 'Chandigarh',
    'Dadra and Nagar Haveli and Daman and Diu', 'Delhi', 'Jammu and Kashmir', 'Ladakh', 'Lakshadweep', 'Puducherry',
  ],
  category: ['General', 'EWS', 'OBC', 'SC', 'ST', 'Other'],
  gender: ['Female', 'Male', 'Other / Non-Binary'],
  course_stream: ['Arts', 'Commerce', 'Computer Science', 'Engineering', 'Pharmacy', 'Science'],
  institution_type: ['Government', 'Government-Aided', 'Private', 'Deemed / Autonomous'],
  income_category: ['BPL', 'EWS', 'Low Income', 'Middle Income', 'Other'],
}
const numericFields = new Set(['age', 'academic_year', 'marks_percentage', 'cgpa', 'previous_exam_percentage', 'annual_family_income'])
function criterionOptions(criterion: NonNullable<Scholarship['criteria']>[number]) {
  const existing = enumOptions[criterion.field_name] || []
  const expected = Array.isArray(criterion.expected_value) ? criterion.expected_value.map(String) : []
  const merged = [...new Set([...existing, ...expected])]
  return merged.length ? merged : null
}

function EligibilityPage() {
  const params = new URLSearchParams(useLocation().search)
  const [list, setList] = useState<Scholarship[]>([])
  const [id, setId] = useState(params.get('scholarship') || '')
  const [item, setItem] = useState<Scholarship | null>(null)
  const [values, setValues] = useState<Record<string, string>>({})
  const [result, setResult] = useState<Record<string, unknown> | null>(null)
  const [explanation, setExplanation] = useState<Record<string, unknown> | null>(null)
  const [explainBusy, setExplainBusy] = useState(false)
  const [explainError, setExplainError] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    api<Scholarship[]>('/scholarships?active_only=false').then(rows => {
      setList(rows)
      if (!id && rows[0]) setId(rows[0].scholarship_id)
    }).catch(() => undefined)
  }, [])
  useEffect(() => {
    if (!id) return
    setError(''); setExplanation(null); setExplainError('')
    api<Scholarship>(`/scholarships/${id}`).then(data => { setItem(data); setValues({}); setResult(null) }).catch(err => setError(err.message))
  }, [id])
  async function submit(event: FormEvent) {
    event.preventDefault(); if (!id) return; setBusy(true); setError(''); setExplanation(null); setExplainError('')
    try {
      const student: Record<string, unknown> = {}
      for (const [key, value] of Object.entries(values)) {
        if (value === '' || value.trim() === '') continue
        if (value === 'true') student[key] = true
        else if (value === 'false') student[key] = false
        else if (numericFields.has(key)) student[key] = Number(value)
        else student[key] = value
      }
      setResult(await post('/eligibility/assess', { scholarship_id: id, student }))
    } catch (err) { setError(err instanceof Error ? err.message : 'Assessment failed.') }
    finally { setBusy(false) }
  }
  async function explain() {
    setExplainBusy(true); setExplainError('')
    try { setExplanation(await post('/eligibility/explain')) }
    catch (err) { setExplainError(err instanceof Error ? err.message : 'AI explanation is currently unavailable.') }
    finally { setExplainBusy(false) }
  }
  const fields = item?.criteria || []
  const needsAltCgpa = fields.some(c => c.field_name === 'marks_percentage') && !fields.some(c => c.field_name === 'cgpa')
  const needsAltPct = fields.some(c => c.field_name === 'cgpa') && !fields.some(c => c.field_name === 'marks_percentage')
  return <><PageTitle eyebrow="RULE-BASED REVIEW" title="Eligibility checker" description="Enter only the information used by the selected scholarship criteria. Leave unknown fields blank — they are evaluated as UNKNOWN, never assumed satisfied." />
    <div className="form-panel"><label>Select scholarship<select value={id} onChange={e => setId(e.target.value)}>{list.map(s => <option value={s.scholarship_id} key={s.scholarship_id}>{s.name}{s.is_active ? '' : ' [INACTIVE]'}</option>)}</select></label>
      {item?.is_synthetic && <div className="alert sample-alert"><b>[SAMPLE / SYNTHETIC]</b> This example is for development and testing only.</div>}
      <form onSubmit={submit}>
        {fields.length === 0 ? <div className="notice"><CircleHelp size={17} /><span>No structured criteria are configured for this scholarship. Submitting will return <b>NEEDS REVIEW</b>.</span></div> : <div className="input-grid">{fields.map((c, idx) => { const options = criterionOptions(c); return <label key={`${c.field_name}-${idx}`}>{c.criterion_label}{c.operator === 'bool' ? <select value={values[c.field_name] ?? ''} onChange={e => setValues({ ...values, [c.field_name]: e.target.value })}><option value="">Prefer not to say / Unknown</option><option value="true">Yes</option><option value="false">No</option></select> : options ? <select value={values[c.field_name] ?? ''} onChange={e => setValues({ ...values, [c.field_name]: e.target.value })}><option value="">Prefer not to say / Unknown</option>{options.map(x => <option key={x}>{x}</option>)}</select> : <div className="number-wrap"><input type={c.field_name === 'date_of_birth' ? 'date' : numericFields.has(c.field_name) ? 'number' : 'text'} min={c.field_name === 'marks_percentage' || c.field_name === 'previous_exam_percentage' || c.field_name === 'cgpa' || c.field_name === 'annual_family_income' || c.field_name === 'age' ? 0 : undefined} max={c.field_name === 'marks_percentage' || c.field_name === 'previous_exam_percentage' ? 100 : c.field_name === 'cgpa' ? 10 : undefined} step={numericFields.has(c.field_name) ? 'any' : undefined} value={values[c.field_name] ?? ''} onChange={e => setValues({ ...values, [c.field_name]: e.target.value })} placeholder="Leave blank if unknown" />{c.unit && <span>{c.unit}</span>}</div>}<small>{c.explanation_template || `Rule: ${c.operator} ${JSON.stringify(c.expected_value)}`}{c.is_mandatory ? ' · Mandatory (blank = UNKNOWN)' : ' · Optional'}</small></label> })}
          {needsAltCgpa && <label>Optional: CGPA (NOT auto-converted to %)<div className="number-wrap"><input type="number" min={0} max={10} step="any" value={values.cgpa ?? ''} onChange={e => setValues({ ...values, cgpa: e.target.value })} placeholder="e.g., 8.5" /><span>CGPA</span></div><small>Provided only to show that mismatched scales remain UNKNOWN.</small></label>}
          {needsAltPct && <label>Optional: Marks Percentage (NOT auto-converted to CGPA)<div className="number-wrap"><input type="number" min={0} max={100} step="any" value={values.marks_percentage ?? ''} onChange={e => setValues({ ...values, marks_percentage: e.target.value })} placeholder="e.g., 82" /><span>%</span></div><small>Provided only to show that mismatched scales remain UNKNOWN.</small></label>}
        </div>}
        {error && <div className="alert error" role="alert">{error}</div>}
        <button className="button primary" disabled={busy}>{busy ? 'Evaluating…' : 'Evaluate eligibility'} <ArrowRight size={16} /></button>
      </form>
    </div>
    {result && <AssessmentResult result={result} scholarshipId={id} explanation={explanation} explainBusy={explainBusy} explainError={explainError} onExplain={explain} />}
  </>
}

function AssessmentResult({ result, scholarshipId, explanation, explainBusy, explainError, onExplain }: { result: Record<string, unknown>; scholarshipId: string; explanation: Record<string, unknown> | null; explainBusy: boolean; explainError: string; onExplain: () => void }) {
  const rows = (result.criterion_results || []) as Array<Record<string, unknown>>
  const overall = String(result.overall_status || 'NEEDS_REVIEW')
  const steps = (explanation?.next_steps || []) as string[]
  return <section className="assessment-panel"><div className={`assessment-status ${overall.toLowerCase()}`}><span>PRELIMINARY ASSESSMENT (AUTHORITATIVE PYTHON ENGINE)</span><h2>{overall.replaceAll('_', ' ')}</h2><p>{String(result.summary_message || '')}</p></div>
    <div className="assessment-body"><h3>Criterion results</h3>{rows.map((row, i) => <div className="criterion-row" key={`${row.field_name}-${i}`}><span className={`status-dot ${String(row.status).toLowerCase()}`} /><b>{String(row.criterion_label)}</b><span className={`criterion-status ${String(row.status).toLowerCase()}`}>{String(row.status)}</span><small>Expected: {String(row.expected_value_display || '')} · Your input: {String(row.student_value_display || '')} — {String(row.reason || '')}</small></div>)}
      <div className="explain-box"><div className="action-row"><button type="button" className="button secondary" disabled={explainBusy} onClick={onExplain}>{explainBusy ? 'Requesting AI explanation…' : 'Explain result with AI (optional)'}</button><Link className="button secondary" to={`/documents?scholarship=${scholarshipId}`}>Analyze documents</Link><Link className="button primary" to="/report">Download report <ArrowRight size={15} /></Link></div>
        {explainError && <div className="alert error" role="alert">{explainError}</div>}
        {explanation && <div className="answer-card"><span className="eyebrow">AI PLAIN-LANGUAGE EXPLANATION (CANNOT OVERRIDE PYTHON STATUS)</span><p>{String(explanation.summary || '')}</p>{steps.length > 0 && <ul className="steps-list">{steps.map((s, idx) => <li key={idx}>{s}</li>)}</ul>}<small>{String(explanation.disclaimer || '')}</small></div>}
      </div>
      <p className="muted">Python eligibility rules provide this preliminary assessment. The scholarship provider makes official decisions.</p>
    </div>
  </section>
}

const DOC_TYPES = ['marksheet', 'income_certificate', 'admission_letter', 'bonafide_certificate', 'domicile_certificate', 'caste_certificate', 'disability_certificate', 'id_proof', 'other']

function DocumentsPage() {
  const params = new URLSearchParams(useLocation().search)
  const [list, setList] = useState<Scholarship[]>([])
  const [id, setId] = useState(params.get('scholarship') || '')
  const [selected, setSelected] = useState<Scholarship | null>(null)
  const [files, setFiles] = useState<FileList | null>(null)
  const [docs, setDocs] = useState<Record<string, unknown>[]>([])
  const [missing, setMissing] = useState<Record<string, unknown> | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => {
    api<Scholarship[]>('/scholarships?active_only=false').then(rows => {
      setList(rows)
      if (!id && rows[0]) setId(rows[0].scholarship_id)
    }).catch(() => undefined)
  }, [])
  useEffect(() => {
    if (!id) return
    setDocs([]); setMissing(null); setError('')
    api<Scholarship>(`/scholarships/${id}`).then(setSelected).catch(() => setSelected(null))
  }, [id])
  async function upload(event: FormEvent) {
    event.preventDefault(); if (!files?.length) return; setBusy(true); setError('')
    try {
      const form = new FormData(); [...files].forEach(file => form.append('files', file))
      const out = await api<{ documents: Record<string, unknown>[]; missing_documents: Record<string, unknown> }>(`/documents/upload?scholarship_id=${encodeURIComponent(id)}`, { method: 'POST', body: form })
      setDocs(out.documents); setMissing(out.missing_documents)
    } catch (err) { setError(err instanceof Error ? err.message : 'Upload failed.') }
    finally { setBusy(false) }
  }
  async function confirm(file_name: string, document_type: string) {
    setError('')
    try {
      const summary = await post<Record<string, unknown>>('/documents/confirm', { file_name, document_type })
      setMissing(summary)
      setDocs(prev => prev.map(doc => doc.file_name === file_name ? { ...doc, student_confirmed_doc_type: document_type } : doc))
    } catch (err) { setError(err instanceof Error ? err.message : 'Could not confirm document.') }
  }
  const items = (missing?.required_items || []) as Array<Record<string, unknown>>
  const missingMandatory = (missing?.missing_mandatory_docs || []) as string[]
  const unidentified = (missing?.unidentified_files || []) as string[]
  const manualReview = (missing?.manual_review_files || []) as string[]
  return <><PageTitle eyebrow="TEMPORARY DOCUMENT REVIEW" title="Document analyzer" description="Review selectable text and compare identified documents against scholarship requirements. Filenames alone are never trusted." />
    <div className="form-panel"><label>Select scholarship<select value={id} onChange={e => setId(e.target.value)}>{list.map(s => <option value={s.scholarship_id} key={s.scholarship_id}>{s.name}{s.is_active ? '' : ' [INACTIVE]'}</option>)}</select></label>
      {selected?.is_synthetic && <div className="alert sample-alert"><b>[SAMPLE / SYNTHETIC]</b> This example is for development and testing only.</div>}
      <form onSubmit={upload} className="upload-form"><label className="upload-zone"><FileSearch size={28} /><b>Choose PDF documents</b><span>PDF only · Maximum 10 MB per file · Deleted immediately after extraction</span><input type="file" accept="application/pdf,.pdf" multiple onChange={e => setFiles(e.target.files)} /></label>
        {files?.length ? <div className="selected-files">{[...files].map(f => <span key={`${f.name}-${f.size}`}>{f.name}</span>)}</div> : null}
        {error && <div className="alert error" role="alert">{error}</div>}
        <button className="button primary" disabled={busy || !files?.length}>{busy ? 'Analyzing…' : 'Analyze documents'} <ArrowRight size={16} /></button>
      </form>
    </div>
    {docs.length > 0 && <section className="panel document-results"><h2>Analysis findings (unverified)</h2>{docs.map((doc, i) => {
      const currentType = String(doc.student_confirmed_doc_type || doc.detected_doc_type || 'unknown')
      return <div className="analysis-doc" key={`${doc.file_name}-${i}`}><div className="document-row"><FileCheck2 size={18} /><div><b>{String(doc.file_name)}</b><small>{String(doc.extraction_status)} · {String(doc.char_count)} characters · Detected: {String(doc.detected_doc_type)}{doc.student_confirmed_doc_type ? ` · Confirmed: ${String(doc.student_confirmed_doc_type)}` : ''}</small></div>{Boolean(doc.manual_review_required) && <span className="review-pill">Manual review</span>}</div>
        {Boolean(doc.status_message) && <p className="muted">{String(doc.status_message)}</p>}
        {Boolean(doc.ai_note) && <div className="notice"><CircleHelp size={16} />{String(doc.ai_note)}</div>}
        {Boolean(doc.summary) && <p><b>Summary (unverified):</b> {String(doc.summary)}</p>}
        {doc.raw_text_excerpt ? <p className="excerpt">{String(doc.raw_text_excerpt)}</p> : null}
        {Array.isArray(doc.extracted_fields) && doc.extracted_fields.length > 0 && <div className="candidate-fields">{(doc.extracted_fields as Array<Record<string, unknown>>).map((field, j) => <span key={j}>{String(field.label)}: {String(field.value)} <small>(unverified)</small></span>)}</div>}
        <label>Confirm or correct document type after reviewing content<select value={currentType === 'unknown' ? '' : currentType} onChange={e => e.target.value && confirm(String(doc.file_name), e.target.value)}><option value="">Select document type</option>{DOC_TYPES.map(x => <option key={x} value={x}>{x.replaceAll('_', ' ')}</option>)}</select></label>
      </div>
    })}
      {missing && <><h2>Required document comparison</h2>
        <div className="summary-grid"><div><span>Missing Mandatory</span><b>{missingMandatory.length}</b></div><div><span>Unidentified Files</span><b>{unidentified.length}</b></div><div><span>Manual Review Files</span><b>{manualReview.length}</b></div></div>
        {items.map((item, i) => <div className="document-row" key={`${item.doc_label}-${i}`}><span className={`status-dot ${String(item.status).toLowerCase()}`} /><b>{String(item.doc_label)}</b><span className={`criterion-status ${String(item.status).toLowerCase()}`}>{String(item.status).replaceAll('_', ' ')}</span><small>{item.is_mandatory ? 'Mandatory' : 'Optional'}</small></div>)}
        <div className="action-row" style={{ marginTop: 18 }}><Link className="button primary" to="/report">Go to assessment report <ArrowRight size={15} /></Link></div>
      </>}
    </section>}
  </>
}

function AssistantPage() {
  const params = new URLSearchParams(useLocation().search)
  const [list, setList] = useState<Scholarship[]>([])
  const [scholarshipId, setScholarshipId] = useState(params.get('scholarship') || '')
  const [health, setHealth] = useState<{ available: boolean; model_installed: boolean; message: string } | null>(null)
  const [question, setQuestion] = useState('')
  const [history, setHistory] = useState<Array<{ question: string; answer: Record<string, unknown> }>>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => {
    api<{ available: boolean; model_installed: boolean; message: string }>('/assistant/health').then(setHealth).catch(() => setHealth({ available: false, model_installed: false, message: 'Local AI status could not be checked. Core non-AI features remain available.' }))
    api<Scholarship[]>('/scholarships?active_only=false').then(setList).catch(() => undefined)
  }, [])
  async function ask(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      const payload: Record<string, unknown> = { question }
      if (scholarshipId) payload.scholarship_id = scholarshipId
      const response = await post<Record<string, unknown>>('/assistant/ask', payload)
      setHistory(prev => [...prev, { question, answer: response }])
      setQuestion('')
    } catch (err) { setError(err instanceof Error ? err.message : 'Assistant request failed.') }
    finally { setBusy(false) }
  }
  return <><PageTitle eyebrow="GROUNDED GUIDANCE" title="AI scholarship assistant" description="Ask questions about the scholarship catalogue and your current session findings." />
    <div className="assistant-layout">
      {health && <div className={`alert ${health.available && health.model_installed ? 'ok-alert' : 'sample-alert'}`}>{health.message}</div>}
      <div className="assistant-intro"><span className="assistant-avatar"><Bot size={28} /></span><div><h2>How can I help?</h2><p>Answers are grounded in available catalogue records and session context. If a detail is unavailable, the assistant should say so.</p></div></div>
      <form onSubmit={ask} className="question-form">
        <label>Scholarship context (optional)<select value={scholarshipId} onChange={e => setScholarshipId(e.target.value)}><option value="">Search across all scholarships</option>{list.map(s => <option key={s.scholarship_id} value={s.scholarship_id}>{s.name}</option>)}</select></label>
        <label htmlFor="question" style={{ marginTop: 14 }}>Your question</label>
        <textarea id="question" rows={4} value={question} onChange={e => setQuestion(e.target.value)} minLength={3} maxLength={2000} placeholder="For example: Which documents are required for this scholarship?" required />
        <button disabled={busy} className="button primary">{busy ? 'Thinking…' : 'Ask assistant'} <ArrowRight size={16} /></button>
      </form>
      {error && <div className="alert error" role="alert">{error}</div>}
      {history.map((entry, idx) => <div className="answer-card" key={idx}><span className="eyebrow">QUESTION {idx + 1}</span><p><b>{entry.question}</b></p><span className="eyebrow">ASSISTANT RESPONSE</span><p>{String(entry.answer.answer)}</p>{Boolean(entry.answer.uncertainty_note) && <div className="notice"><CircleHelp size={17} />{String(entry.answer.uncertainty_note)}</div>}{Array.isArray(entry.answer.sources) && entry.answer.sources.length > 0 && <div className="source-list"><b>Sources</b>{(entry.answer.sources as string[]).map(x => <div key={x}>{x}</div>)}</div>}<small>{String(entry.answer.disclaimer || '')}</small></div>)}
      <div className="notice"><ShieldCheck size={18} /><span>The AI assistant does not decide eligibility. Python’s deterministic eligibility engine remains authoritative.</span></div>
    </div>
  </>
}

function ReportPage() {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function download() {
    setError(''); setBusy(true)
    try {
      const res = await fetch(`${API_BASE}/report/download`, { credentials: 'include' })
      if (!res.ok) { const body = await res.json().catch(() => ({})); throw new Error(body.detail || 'Report is not available.') }
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url; a.download = 'scholarship-assessment.pdf'; a.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (err) { setError(err instanceof Error ? err.message : 'Download failed.') }
    finally { setBusy(false) }
  }
  return <><PageTitle eyebrow="YOUR SESSION SUMMARY" title="Assessment report" description="Generate a downloadable preliminary report for the assessment in this session." /><div className="report-card"><div className="report-icon"><FileDown size={30} /></div><h2>Download your assessment report</h2><p>The report includes the Python eligibility assessment, criterion-level outcomes, and any document review findings from this temporary session.</p>{error && <div className="alert error" role="alert">{error}</div>}<button className="button primary" disabled={busy} onClick={download}>{busy ? 'Generating…' : 'Generate PDF report'} <ArrowRight size={16} /></button><small>Reports are generated in memory and are not stored on the server.</small></div><div className="notice"><CircleHelp size={18} /><span>Complete an eligibility assessment first. Reports are preliminary guidance only.</span></div></>
}

export default function App() {
  return <Routes><Route path="/login" element={<AuthPage mode="login" />} /><Route path="/register" element={<AuthPage mode="register" />} /><Route element={<Protected />}><Route path="/" element={<Navigate to="/dashboard" replace />} /><Route path="/dashboard" element={<Dashboard />} /><Route path="/scholarships" element={<Explorer />} /><Route path="/scholarships/:id" element={<ScholarshipDetailPage />} /><Route path="/eligibility" element={<EligibilityPage />} /><Route path="/documents" element={<DocumentsPage />} /><Route path="/assistant" element={<AssistantPage />} /><Route path="/report" element={<ReportPage />} /></Route><Route path="*" element={<Navigate to="/" replace />} /></Routes>
}
