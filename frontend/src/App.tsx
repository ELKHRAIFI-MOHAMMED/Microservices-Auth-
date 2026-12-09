import axios from "axios";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { Link, Navigate, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { api, ensureCsrfCookie, errorMessage } from "./api";

type User = {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  role: string;
};

type Result = {
  status: number | "error";
  duration: number;
  data: unknown;
};

function failedResult(error: unknown, duration: number): Result {
  if (axios.isAxiosError(error)) {
    return {
      status: error.response?.status || "error",
      duration,
      data: error.response?.data || { detail: errorMessage(error) },
    };
  }
  return { status: "error", duration, data: { detail: errorMessage(error) } };
}

const routeExamples = [
  { method: "GET", path: "/api/users/me/", label: "My profile" },
  { method: "GET", path: "/api/users/", label: "User directory" },
  { method: "GET", path: "/api/integrations/me/", label: "My integrations" },
  { method: "POST", path: "/api/integrations/", label: "Create integration", body: { name: "GitHub", provider: "github" } },
  { method: "GET", path: "/api/orders/me/", label: "My orders" },
  { method: "POST", path: "/api/orders/", label: "Create order", body: { total: "24.50" } },
];

function App() {
  const [user, setUser] = useState<User | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [notice, setNotice] = useState("");

  const loadUser = useCallback(async () => {
    try {
      const { data } = await api.get<User>("/api/auth/me/");
      setUser(data);
    } catch {
      setUser(null);
    } finally {
      setAuthChecked(true);
    }
  }, []);

  const acceptUser = useCallback((authenticatedUser: User) => {
    setUser(authenticatedUser);
    setNotice("");
  }, []);

  useEffect(() => {
    void loadUser();
    const onUnauthorized = () => setUser(null);
    const onForbidden = () => setNotice("That action is not permitted for this account.");
    window.addEventListener("gateway:unauthorized", onUnauthorized);
    window.addEventListener("gateway:forbidden", onForbidden);
    return () => {
      window.removeEventListener("gateway:unauthorized", onUnauthorized);
      window.removeEventListener("gateway:forbidden", onForbidden);
    };
  }, [loadUser]);

  const logout = async () => {
    try {
      await ensureCsrfCookie();
      await api.post("/api/auth/logout/");
    } catch (error) {
      setNotice(errorMessage(error));
    } finally {
      setUser(null);
    }
  };

  if (!authChecked) return <div className="boot-screen">Connecting to Transit…</div>;

  return (
    <div className="app-shell">
      {user && (
        <aside className="sidebar">
          <Link className="brand" to="/">
            <span className="brand-mark" aria-hidden="true">T</span>
            <span>transit<span className="brand-light">/console</span></span>
          </Link>
          <div className="workspace-label">Workspace</div>
          <nav className="side-nav" aria-label="Main navigation">
            <NavLink end to="/" className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}>
              <span className="nav-glyph">◫</span> Overview
            </NavLink>
            <NavLink to="/explorer" className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}>
              <span className="nav-glyph">⌘</span> Service explorer
            </NavLink>
          </nav>
          <div className="sidebar-bottom">
            <span className="live-dot" /> Gateway online
            <button className="signout-button" onClick={logout}>Sign out</button>
          </div>
        </aside>
      )}
      <main className={user ? "main-content" : "main-content auth-layout"}>
        {notice && <div className="notice" role="status">{notice}<button onClick={() => setNotice("")}>Dismiss</button></div>}
        <Routes>
          <Route path="/login" element={user ? <Navigate to="/" replace /> : <AuthPage mode="login" onAuthenticated={acceptUser} />} />
          <Route path="/register" element={user ? <Navigate to="/" replace /> : <AuthPage mode="register" onAuthenticated={acceptUser} />} />
          <Route path="/explorer" element={user ? <ExplorerPage /> : <Navigate to="/login" replace />} />
          <Route path="/" element={user ? <DashboardPage user={user} /> : <Navigate to="/login" replace />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}

function AuthPage({ mode, onAuthenticated }: { mode: "login" | "register"; onAuthenticated: (user: User) => void }) {
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const register = mode === "register";

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    const values = Object.fromEntries(new FormData(event.currentTarget).entries());
    try {
      await ensureCsrfCookie();
      if (register) await api.post("/api/auth/register/", values);
      const { data } = await api.post<User>("/api/auth/login/", {
        email: values.email,
        password: values.password,
      });
      onAuthenticated(data);
      navigate("/");
    } catch (requestError) {
      setError(errorMessage(requestError));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="auth-card">
      <div className="auth-emblem">T</div>
      <p className="eyebrow">Transit gateway console</p>
      <h1>{register ? "Create your account" : "Sign in to your workspace"}</h1>
      <p className="auth-intro">A clear view of every service request, from one gateway.</p>
      <form onSubmit={submit} className="auth-form">
        {register && <>
          <label>First name<input name="first_name" autoComplete="given-name" /></label>
          <label>Last name<input name="last_name" autoComplete="family-name" /></label>
        </>}
        <label>Email address<input name="email" type="email" autoComplete="email" required /></label>
        <label>Password<input name="password" type="password" autoComplete={register ? "new-password" : "current-password"} minLength={register ? 8 : undefined} required /></label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="primary-button" disabled={busy}>{busy ? "Working…" : register ? "Create account" : "Sign in"}</button>
      </form>
      <p className="auth-switch">
        {register ? "Already registered?" : "New to Transit?"}{" "}
        <Link to={register ? "/login" : "/register"}>{register ? "Sign in" : "Create an account"}</Link>
      </p>
    </section>
  );
}

function DashboardPage({ user }: { user: User }) {
  const [gateway, setGateway] = useState<"checking" | "online" | "offline">("checking");
  useEffect(() => {
    api.get("/health").then(() => setGateway("online")).catch(() => setGateway("offline"));
  }, []);

  return (
    <>
      <header className="page-header">
        <div>
          <p className="eyebrow">Your workspace</p>
          <h1>Good to see you{user.first_name ? `, ${user.first_name}` : ""}.</h1>
          <p className="muted">One front door. Four services. Every request visible.</p>
        </div>
        <span className={`status-pill ${gateway}`}><i /> Gateway {gateway}</span>
      </header>
      <section className="welcome-strip">
        <div>
          <span className="strip-label">Signed in as</span>
          <strong>{user.email}</strong>
          <span className="role-tag">{user.role}</span>
        </div>
        <Link className="text-link" to="/explorer">Open service explorer <span aria-hidden="true">↗</span></Link>
      </section>
      <div className="section-heading">
        <div><p className="eyebrow">Connected services</p><h2>Service map</h2></div>
        <span className="small-muted">Requests travel through Nginx</span>
      </div>
      <section className="service-map" aria-label="Available microservices">
        <ServiceRow name="Auth service" route="/api/auth/*" detail="Identity · JWT · JWKS" badge="Session active" active />
        <ServiceRow name="User service" route="/api/users/*" detail="Profiles · roles" badge="Ready" />
        <ServiceRow name="Integration service" route="/api/integrations/*" detail="Connected providers" badge="Ready" />
        <ServiceRow name="Order service" route="/api/orders/*" detail="Order records" badge="Ready" />
      </section>
      <div className="architecture-note">
        <div className="note-icon">↳</div>
        <p><strong>Every service checks the pass.</strong> Your HTTP-only cookie travels to the gateway; each backend verifies the token signature itself.</p>
      </div>
    </>
  );
}

function ServiceRow({ name, route, detail, badge, active = false }: { name: string; route: string; detail: string; badge: string; active?: boolean }) {
  return (
    <article className={`service-row ${active ? "service-active" : ""}`}>
      <span className="service-node" aria-hidden="true"><i /></span>
      <div className="service-main"><h3>{name}</h3><span>{detail}</span></div>
      <code className="route-code">{route}</code>
      <span className={`row-state ${active ? "state-active" : ""}`}><i />{badge}</span>
    </article>
  );
}

function ExplorerPage() {
  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Live requests</p><h1>Service explorer</h1><p className="muted">Make real calls through the gateway and inspect the response.</p></div>
        <span className="endpoint-chip">{window.location.origin}</span>
      </header>
      <section className="explorer-section">
        <div className="section-heading"><div><p className="eyebrow">Read & create</p><h2>Service checks</h2></div></div>
        <div className="check-grid">
          <RequestCard title="Users" accent="pine" routes={routeExamples.slice(0, 2)} />
          <RequestCard title="Integrations" accent="mint" routes={routeExamples.slice(2, 4)} />
          <RequestCard title="Orders" accent="gold" routes={routeExamples.slice(4, 6)} />
        </div>
      </section>
      <ApiExplorer />
    </>
  );
}

function RequestCard({ title, accent, routes }: { title: string; accent: string; routes: typeof routeExamples }) {
  const [results, setResults] = useState<Record<string, Result>>({});
  async function run(item: (typeof routeExamples)[number]) {
    const start = performance.now();
    try {
      const response = await api.request({ method: item.method, url: item.path, data: item.body });
      setResults((old) => ({ ...old, [item.path]: { status: response.status, duration: Math.round(performance.now() - start), data: response.data } }));
    } catch (error) {
      setResults((old) => ({ ...old, [item.path]: failedResult(error, Math.round(performance.now() - start)) }));
    }
  }
  return (
    <article className={`check-card accent-${accent}`}>
      <header className="check-card-header"><h3>{title}</h3><span className="mini-line" /></header>
      {routes.map((item) => {
        const result = results[item.path];
        return (
          <div className="request-item" key={item.path}>
            <div className="request-meta"><span className={`method method-${item.method.toLowerCase()}`}>{item.method}</span><code>{item.path}</code></div>
            <div className="request-actions"><span>{item.label}</span><button onClick={() => void run(item)}>Run request</button></div>
            {result && <ResultView result={result} />}
          </div>
        );
      })}
    </article>
  );
}

function ResultView({ result }: { result: Result }) {
  return (
    <div className="result-box">
      <div className="result-meta"><span className={result.status === "error" || result.status >= 400 ? "result-fail" : "result-ok"}>{result.status}</span><span>{result.duration} ms</span></div>
      <pre>{JSON.stringify(result.data, null, 2)}</pre>
    </div>
  );
}

function ApiExplorer() {
  const [method, setMethod] = useState("GET");
  const [path, setPath] = useState("/api/users/me/");
  const [body, setBody] = useState('{\n  "name": "Example"\n}');
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");

  async function execute(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    if (!path.startsWith("/api/")) {
      setError("Use a gateway API path beginning with /api/.");
      return;
    }
    let data: unknown;
    if (["POST", "PUT"].includes(method)) {
      try { data = JSON.parse(body); } catch { setError("Request body must be valid JSON."); return; }
    }
    const start = performance.now();
    try {
      const response = await api.request({ method, url: path, data });
      setResult({ status: response.status, duration: Math.round(performance.now() - start), data: response.data });
    } catch (requestError) {
      setResult(failedResult(requestError, Math.round(performance.now() - start)));
    }
  }

  return (
    <section className="manual-explorer">
      <div className="section-heading"><div><p className="eyebrow">Bring your own request</p><h2>API explorer</h2></div><span className="small-muted">All paths are gateway-relative</span></div>
      <form onSubmit={execute} className="api-form">
        <div className="api-controls">
          <label>Method<select value={method} onChange={(event) => setMethod(event.target.value)}>{["GET", "POST", "PUT", "DELETE"].map((item) => <option key={item}>{item}</option>)}</select></label>
          <label className="path-field">Endpoint<input value={path} onChange={(event) => setPath(event.target.value)} placeholder="/api/users/me/" required /></label>
          <button className="primary-button" type="submit">Send request</button>
        </div>
        {method !== "GET" && method !== "DELETE" && <label className="body-field">JSON body<textarea value={body} onChange={(event) => setBody(event.target.value)} rows={5} spellCheck={false} /></label>}
        {error && <p className="form-error" role="alert">{error}</p>}
      </form>
      {result && <ResultView result={result} />}
    </section>
  );
}

export default App;
