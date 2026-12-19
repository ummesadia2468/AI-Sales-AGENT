import { useEffect, useState } from "react";
import { createClient, type Session } from "@supabase/supabase-js";

const SUPABASE_URL = import.meta.env.VITE_SUPABASE_URL as string | undefined;
const SUPABASE_ANON_KEY = import.meta.env.VITE_SUPABASE_ANON_KEY as
  | string
  | undefined;
const API_URL = (
  (import.meta.env.VITE_API_URL as string | undefined) ||
  ""
).replace(/\/$/, "");

const supabase =
  SUPABASE_URL && SUPABASE_ANON_KEY
    ? createClient(SUPABASE_URL, SUPABASE_ANON_KEY)
    : null;

type Overview = {
  total_visitors: number;
  total_conversations: number;
  interested_customers: number;
  qualified_leads: number;
  existing_form_submissions: number;
  conversion_rate: number;
  conversion_formula: string;
};

type Paginated<T> = {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
};

type Lead = {
  id: string;
  status: string;
  lead_stage?: string;
  source_url?: string;
  lead_source?: string;
  requirements: string;
  created_at: string;
  customer?: {
    name?: string;
    email?: string;
    phone?: string;
    company?: string;
  } | null;
};

type Conversation = {
  id: string;
  status: string;
  external_reference?: string;
  created_at: string;
  updated_at?: string;
  customer?: { name?: string; email?: string; phone?: string } | null;
  messages: Array<{ role: string; content: string; created_at?: string }>;
  message_count: number;
};

const dateToday = () => new Date().toISOString().slice(0, 10);
const dateThirtyDaysAgo = () => {
  const date = new Date();
  date.setDate(date.getDate() - 30);
  return date.toISOString().slice(0, 10);
};

export default function App() {
  const [session, setSession] = useState<Session | null>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState("");
  const [authLoading, setAuthLoading] = useState(true);

  useEffect(() => {
    if (!supabase) {
      setAuthLoading(false);
      return;
    }
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setAuthLoading(false);
    });
    const { data } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      setSession(nextSession);
    });
    return () => data.subscription.unsubscribe();
  }, []);

  async function login(event: React.FormEvent) {
    event.preventDefault();
    if (!supabase) {
      setAuthError("Supabase environment variables are not configured.");
      return;
    }
    setAuthLoading(true);
    setAuthError("");
    const { error } = await supabase.auth.signInWithPassword({
      email,
      password,
    });
    if (error) setAuthError(error.message);
    setAuthLoading(false);
  }

  async function logout() {
    await supabase?.auth.signOut();
  }

  if (authLoading) {
    return <div className="texitech-auth-shell"><div className="texitech-loading-card">Loading dashboard...</div></div>;
  }
  if (!session) {
    return (
      <main className="texitech-auth-shell">
        <form className="texitech-login" onSubmit={login}>
          <div className="texitech-login-brand">T</div>
          <h1>Texitech Admin</h1>
          <p>Sign in with an authorized CEO or Developer account.</p>
          <label>Email<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
          <label>Password<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
          {authError && <div className="texitech-error" role="alert">{authError}</div>}
          <button type="submit">Sign in</button>
        </form>
      </main>
    );
  }

  return <Dashboard session={session} onLogout={logout} />;
}

function Dashboard({
  session,
  onLogout,
}: {
  session: Session;
  onLogout: () => void;
}) {
  const [active, setActive] = useState("Overview");
  const [role, setRole] = useState("");
  const [dateFrom, setDateFrom] = useState(dateThirtyDaysAgo());
  const [dateTo, setDateTo] = useState(dateToday());
  const [overview, setOverview] = useState<Overview | null>(null);
  const [leads, setLeads] = useState<Paginated<Lead> | null>(null);
  const [conversations, setConversations] = useState<Paginated<Conversation> | null>(null);
  const [demand, setDemand] = useState<Array<{ name: string; requests: number }>>([]);
  const [services, setServices] = useState<Array<{ name: string; requests: number }>>([]);
  const [crawlStatus, setCrawlStatus] = useState<{ jobs: Array<Record<string, unknown>>; recent_logs: Array<Record<string, unknown>> } | null>(null);
  const [knowledgeStatus, setKnowledgeStatus] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [leadStatus, setLeadStatus] = useState("");
  const [leadStage, setLeadStage] = useState("");
  const [leadSource, setLeadSource] = useState("");
  const [page, setPage] = useState(1);

  const token = session.access_token;

  async function api(path: string) {
    const response = await fetch(`${API_URL}/api/v1/admin${path}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!response.ok) {
      const body = await response.json().catch(() => null);
      throw new Error(body?.detail || `Request failed (${response.status})`);
    }
    return response;
  }

  async function load() {
    setLoading(true);
    setError("");
    try {
      const range = `date_from=${dateFrom}&date_to=${dateTo}`;
      const [statusRes, overviewRes, leadsRes, conversationsRes, demandRes, servicesRes, crawlRes, knowledgeRes] =
        await Promise.all([
          api("/status"),
          api(`/overview?${range}`),
          api(`/leads?${range}&search=${encodeURIComponent(search)}&status=${encodeURIComponent(leadStatus)}&lead_stage=${encodeURIComponent(leadStage)}&lead_source=${encodeURIComponent(leadSource)}&page=${page}&page_size=25`),
          api(`/conversations?${range}&search=${encodeURIComponent(search)}&page=${page}&page_size=25`),
          api(`/demand?${range}`),
          api(`/services?${range}`),
          api("/crawl-status"),
          api("/knowledge-status"),
        ]);
      setRole((await statusRes.json()).role);
      setOverview(await overviewRes.json());
      setLeads(await leadsRes.json());
      setConversations(await conversationsRes.json());
      setDemand((await demandRes.json()).items);
      setServices((await servicesRes.json()).items);
      setCrawlStatus(await crawlRes.json());
      setKnowledgeStatus(await knowledgeRes.json());
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to load dashboard data.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, [dateFrom, dateTo, search, leadStatus, leadStage, leadSource, page, token]);

  function exportReport(kind: string) {
    void (async () => {
      const response = await api(`/export/${kind}`);
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `texitech-${kind}.csv`;
      link.click();
      URL.revokeObjectURL(url);
    })();
  }

  const nav = [
    "Overview",
    "Leads",
    "Conversations",
    "Products",
    "Services",
    "Crawls",
    "Knowledge",
  ];

  return (
    <div className="texitech-dashboard">
      <aside className="texitech-sidebar">
        <div className="texitech-brand"><span>T</span><strong>Texitech</strong></div>
        <nav aria-label="Dashboard navigation">
          {nav.map((item) => (
            <button key={item} className={active === item ? "active" : ""} onClick={() => setActive(item)}>
              {item}
            </button>
          ))}
        </nav>
        <div className="texitech-account">
          <span>{session.user.email}</span>
          <small>{role || "Authorized account"} · {role === "ceo" ? "Read only" : "Admin"}</small>
          <button type="button" onClick={onLogout}>Sign out</button>
        </div>
      </aside>

      <main className="texitech-main">
        <header className="texitech-topbar">
          <div><small>Texitech AI Sales</small><h1>{active}</h1></div>
          <div className="texitech-dates">
            <label>From<input type="date" value={dateFrom} onChange={(event) => setDateFrom(event.target.value)} /></label>
            <label>To<input type="date" value={dateTo} onChange={(event) => setDateTo(event.target.value)} /></label>
          </div>
        </header>

        {error && <div className="texitech-error" role="alert">{error}</div>}
        {loading ? (
          <div className="texitech-loading">Loading real Supabase data…</div>
        ) : (
          <>
            {active === "Overview" && overview && (
              <OverviewView overview={overview} demand={demand} services={services} onExport={exportReport} />
            )}
            {active === "Leads" && leads && (
              <LeadsView
                leads={leads}
                search={search}
                setSearch={setSearch}
                statusFilter={leadStatus}
                setStatusFilter={setLeadStatus}
                stage={leadStage}
                setStage={setLeadStage}
                source={leadSource}
                setSource={setLeadSource}
                page={page}
                setPage={setPage}
                onExport={() => exportReport("leads")}
              />
            )}
            {active === "Conversations" && conversations && (
              <ConversationsView
                conversations={conversations}
                search={search}
                setSearch={setSearch}
                page={page}
                setPage={setPage}
                onExport={() => exportReport("conversations")}
              />
            )}
            {active === "Products" && <DemandView demand={demand} />}
            {active === "Services" && <ServicesView services={services} />}
            {active === "Crawls" && <CrawlsView crawlStatus={crawlStatus} />}
            {active === "Knowledge" && <KnowledgeView knowledgeStatus={knowledgeStatus} onExport={() => exportReport("knowledge")} />}
          </>
        )}
      </main>
    </div>
  );
}

function MetricCards({ overview }: { overview: Overview }) {
  const cards = [
    ["Visitors", overview.total_visitors],
    ["Conversations", overview.total_conversations],
    ["Interested customers", overview.interested_customers],
    ["Qualified leads", overview.qualified_leads],
    ["Form submissions", overview.existing_form_submissions],
  ];
  return (
    <section className="texitech-metrics" aria-label="Key metrics">
      {cards.map(([label, value]) => (
        <article key={String(label)}>
          <span>{label}</span>
          <strong>{value}</strong>
        </article>
      ))}
      <article className="texitech-conversion">
        <span>Lead conversion</span>
        <strong>{overview.conversion_rate}%</strong>
        <small>{overview.conversion_formula}</small>
      </article>
    </section>
  );
}

function OverviewView({
  overview,
  demand,
  services,
  onExport,
}: {
  overview: Overview;
  demand: Array<{ name: string; requests: number }>;
  services: Array<{ name: string; requests: number }>;
  onExport: (kind: string) => void;
}) {
  return (
    <>
      <MetricCards overview={overview} />
      <div className="texitech-grid-two">
        <Distribution title="Product demand" items={demand} />
        <Distribution title="Most requested services" items={services} />
      </div>
      <section className="texitech-panel">
        <div className="texitech-panel-heading">
          <div><h2>Reports</h2><p>Export real database records as CSV.</p></div>
        </div>
        <div className="texitech-export-grid">
          {["leads", "conversations", "customers", "crawls", "knowledge"].map((kind) => (
            <button type="button" key={kind} onClick={() => onExport(kind)}>
              Export {kind}
            </button>
          ))}
        </div>
      </section>
    </>
  );
}

function Distribution({
  title,
  items,
}: {
  title: string;
  items: Array<{ name: string; requests: number }>;
}) {
  const max = Math.max(...items.map((item) => item.requests), 1);
  return (
    <section className="texitech-panel">
      <div className="texitech-panel-heading"><div><h2>{title}</h2><p>From real lead requirements and conversation messages.</p></div></div>
      {items.length ? (
        <div className="texitech-bars">
          {items.slice(0, 8).map((item) => (
            <div key={item.name}>
              <span>{item.name}</span>
              <div><i style={{ width: `${(item.requests / max) * 100}%` }} /></div>
              <strong>{item.requests}</strong>
            </div>
          ))}
        </div>
      ) : <EmptyState text="No recorded demand in this date range." />}
    </section>
  );
}

function LeadsView({
  leads,
  search,
  setSearch,
  statusFilter,
  setStatusFilter,
  stage,
  setStage,
  source,
  setSource,
  page,
  setPage,
  onExport,
}: {
  leads: Paginated<Lead>;
  search: string;
  setSearch: (value: string) => void;
  statusFilter: string;
  setStatusFilter: (value: string) => void;
  stage: string;
  setStage: (value: string) => void;
  source: string;
  setSource: (value: string) => void;
  page: number;
  setPage: (value: number) => void;
  onExport: () => void;
}) {
  return (
    <section className="texitech-panel texitech-table-panel">
      <div className="texitech-panel-heading">
        <div><h2>Leads</h2><p>{leads.total} records found</p></div>
        <button type="button" className="texitech-export-button" onClick={onExport}>Export CSV</button>
      </div>
      <div className="texitech-toolbar">
        <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search customer or requirement" />
        <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
          <option value="">All statuses</option>
          <option value="new">New</option>
          <option value="qualified">Qualified</option>
          <option value="contacted">Contacted</option>
          <option value="converted">Converted</option>
          <option value="closed">Closed</option>
        </select>
        <select value={stage} onChange={(event) => setStage(event.target.value)}>
          <option value="">All lead stages</option>
          <option value="interested_customer">Interested</option>
          <option value="qualified_lead">Qualified</option>
          <option value="form_submitted_lead">Form submitted</option>
        </select>
        <select value={source} onChange={(event) => setSource(event.target.value)}>
          <option value="">All sources</option>
          <option value="Conversation">Conversation</option>
          <option value="Existing inquiry form">Existing inquiry form</option>
        </select>
      </div>
      {leads.items.length ? (
        <div className="texitech-table-wrap">
          <table>
            <thead><tr><th>Customer</th><th>Requirements</th><th>Stage</th><th>Status</th><th>Source</th><th>Created</th></tr></thead>
            <tbody>
              {leads.items.map((lead) => (
                <tr key={lead.id}>
                  <td><strong>{lead.customer?.name || "Unknown customer"}</strong><small>{lead.customer?.email || "No email"}<br />{lead.customer?.company || ""}</small></td>
                  <td>{lead.requirements}</td>
                  <td><span className="texitech-badge">{lead.lead_stage || "qualified_lead"}</span></td>
                  <td>{lead.status}</td>
                  <td>{lead.lead_source}</td>
                  <td>{lead.created_at ? new Date(lead.created_at).toLocaleString() : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : <EmptyState text="No leads match these filters." />}
      <Pagination page={page} pages={leads.pages} setPage={setPage} />
    </section>
  );
}

function ConversationsView({
  conversations,
  search,
  setSearch,
  page,
  setPage,
  onExport,
}: {
  conversations: Paginated<Conversation>;
  search: string;
  setSearch: (value: string) => void;
  page: number;
  setPage: (value: number) => void;
  onExport: () => void;
}) {
  const [selected, setSelected] = useState<Conversation | null>(null);
  return (
    <section className="texitech-panel texitech-table-panel">
      <div className="texitech-panel-heading">
        <div><h2>Customer conversations</h2><p>{conversations.total} conversations found</p></div>
        <button type="button" className="texitech-export-button" onClick={onExport}>Export CSV</button>
      </div>
      <div className="texitech-toolbar">
        <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search conversation or customer" />
      </div>
      {conversations.items.length ? (
        <div className="texitech-conversation-layout">
          <div className="texitech-table-wrap">
            <table>
              <thead><tr><th>Customer</th><th>Status</th><th>Messages</th><th>Updated</th></tr></thead>
              <tbody>
                {conversations.items.map((conversation) => (
                  <tr key={conversation.id} className={selected?.id === conversation.id ? "selected" : ""} onClick={() => setSelected(conversation)}>
                    <td><strong>{conversation.customer?.name || "Visitor"}</strong><small>{conversation.external_reference || conversation.id}</small></td>
                    <td>{conversation.status}</td>
                    <td>{conversation.message_count}</td>
                    <td>{conversation.updated_at ? new Date(conversation.updated_at).toLocaleString() : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <aside className="texitech-thread">
            {selected ? (
              <>
                <h3>{selected.customer?.name || "Visitor"}</h3>
                <p>{selected.customer?.email || "No customer details"} · {selected.customer?.phone || "No phone"}</p>
                <div>
                  {selected.messages.map((message, index) => (
                    <div className={`texitech-thread-message ${message.role}`} key={`${message.role}-${index}`}>
                      <small>{message.role}</small>
                      <p>{message.content}</p>
                    </div>
                  ))}
                </div>
              </>
            ) : <EmptyState text="Select a conversation to view the history." />}
          </aside>
        </div>
      ) : <EmptyState text="No conversations match these filters." />}
      <Pagination page={page} pages={conversations.pages} setPage={setPage} />
    </section>
  );
}

function DemandView({ demand }: { demand: Array<{ name: string; requests: number }> }) {
  return <Distribution title="Product demand" items={demand} />;
}

function ServicesView({ services }: { services: Array<{ name: string; requests: number }> }) {
  return <Distribution title="Most requested services" items={services} />;
}

function CrawlsView({
  crawlStatus,
}: {
  crawlStatus: { jobs: Array<Record<string, unknown>>; recent_logs: Array<Record<string, unknown>> } | null;
}) {
  const jobs = crawlStatus?.jobs || [];
  const logs = crawlStatus?.recent_logs || [];
  return (
    <div className="texitech-grid-two">
      <section className="texitech-panel">
        <div className="texitech-panel-heading"><div><h2>Crawl jobs</h2><p>Real crawl job records.</p></div></div>
        {jobs.length ? <div className="texitech-record-list">{jobs.slice(0, 50).map((job, index) => (
          <article key={String(job.id || index)}><strong>{String(job.source_name || "Unknown source")}</strong><span>{String(job.status || "unknown")}</span><small>{String(job.created_at || "")}</small></article>
        ))}</div> : <EmptyState text="No crawl jobs recorded." />}
      </section>
      <section className="texitech-panel">
        <div className="texitech-panel-heading"><div><h2>Recent crawl logs</h2><p>Latest crawl activity.</p></div></div>
        {logs.length ? <div className="texitech-record-list">{logs.map((log, index) => (
          <article key={String(log.id || index)}><strong>{String(log.level || "info")}</strong><span>{String(log.message || "")}</span><small>{String(log.created_at || "")}</small></article>
        ))}</div> : <EmptyState text="No crawl logs recorded." />}
      </section>
    </div>
  );
}

function KnowledgeView({
  knowledgeStatus,
  onExport,
}: {
  knowledgeStatus: Record<string, unknown> | null;
  onExport: () => void;
}) {
  const items = (knowledgeStatus?.items as Array<Record<string, unknown>>) || [];
  const statusCounts = (knowledgeStatus?.status_counts as Record<string, number>) || {};
  return (
    <section className="texitech-panel texitech-table-panel">
      <div className="texitech-panel-heading">
        <div><h2>Knowledge base</h2><p>{String(knowledgeStatus?.documents || 0)} documents · {String(knowledgeStatus?.stale || 0)} stale</p></div>
        <button type="button" className="texitech-export-button" onClick={onExport}>Export CSV</button>
      </div>
      <div className="texitech-status-chips">
        {Object.entries(statusCounts).map(([status, count]) => <span key={status}>{status}: {count}</span>)}
      </div>
      {items.length ? <div className="texitech-table-wrap"><table>
        <thead><tr><th>Document</th><th>Source</th><th>Status</th><th>Chunks</th><th>Updated</th></tr></thead>
        <tbody>{items.map((item, index) => (
          <tr key={String(item.id || index)}>
            <td>{String(item.title || "Untitled")}</td>
            <td>{String(item.source_url || "")}</td>
            <td><span className="texitech-badge">{String(item.status || "unknown")}</span></td>
            <td>{String(item.chunk_count ?? 0)}</td>
            <td>{String(item.updated_at || "")}</td>
          </tr>
        ))}</tbody>
      </table></div> : <EmptyState text="No knowledge documents recorded." />}
    </section>
  );
}

function Pagination({
  page,
  pages,
  setPage,
}: {
  page: number;
  pages: number;
  setPage: (value: number) => void;
}) {
  return (
    <div className="texitech-pagination">
      <button type="button" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
      <span>Page {page} of {pages}</span>
      <button type="button" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
    </div>
  );
}

function EmptyState({ text }: { text: string }) {
  return <div className="texitech-empty">{text}</div>;
}

