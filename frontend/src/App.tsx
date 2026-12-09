import { Component, useEffect, useMemo, useRef, useState } from "react";
import type { ErrorInfo, ReactNode } from "react";
import {
  BrowserRouter,
  NavLink,
  Route,
  Routes,
  useLocation,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import {
  ArrowRight,
  Building2,
  Calendar,
  Clock,
  Compass,
  Database,
  ExternalLink,
  GraduationCap,
  Home,
  Info,
  MapPin,
  Menu,
  Search,
  Share2,
  Users,
  X,
} from "lucide-react";
import { api } from "./api/client";
import type { EntityDetail, EntitySummary, PageResult } from "./api/types";
import {
  Breadcrumbs,
  CopyIdButton,
  DataNotice,
  EmptyBlock,
  EntityMark,
  ErrorBlock,
  LoadingBlock,
  PageHeader,
  RuledSection,
  UnavailableBlock,
} from "./components/shared";
import { SIT_IDENTITY } from "./data/sitOverviewData";
import {
  ACADEMIC_CALENDAR_EVENTS,
  ACADEMIC_CALENDAR_META,
  CALENDAR_CATEGORY_ORDER,
} from "./data/academicCalendarData";
import type {
  AcademicCalendarEvent,
  CalendarCategory,
} from "./data/academicCalendarData";
import { humanize } from "./utils/format";
import {
  classifyOrganization,
  ORGANIZATION_SECTION_META,
} from "./utils/organizationClassification";
import type { OrganizationGroup } from "./utils/organizationClassification";
import { useResource } from "./hooks/useResource";
import { GraphPage } from "./pages/GraphPage";
import "./index.css";

function useDebounced(value: string, delay = 300): string {
  const [result, setResult] = useState(value);
  useEffect(() => {
    const timer = window.setTimeout(() => setResult(value), delay);
    return () => window.clearTimeout(timer);
  }, [value, delay]);
  return result;
}

const navItems = [
  { to: "/", label: "Overview", end: true, icon: Home },
  { to: "/departments", label: "Departments", icon: Building2 },
  { to: "/organizations", label: "Clubs & Organizations", icon: Users },
  { to: "/graph", label: "Knowledge Graph", icon: Share2 },
  { to: "/timetable", label: "Timetable", icon: Clock },
  { to: "/calendar", label: "Academic Calendar", icon: Calendar },
  { to: "/about", label: "About", icon: Info },
];

type ThemeChoice = "system" | "light" | "dark";
function getSavedTheme(): ThemeChoice {
  try {
    const saved = localStorage.getItem("infonet-theme");
    return saved === "light" || saved === "dark" ? saved : "light";
  } catch {
    return "light";
  }
}

function BrandCrest() {
  return (
    <span className="brand-crest" aria-hidden="true">
      <svg viewBox="0 0 24 24" width="18" height="18" fill="none">
        <circle cx="12" cy="12" r="8" stroke="currentColor" strokeWidth="1.8" />
        <circle cx="12" cy="12" r="3" fill="currentColor" />
        <path
          d="M12 2v3M12 19v3M2 12h3M19 12h3"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
      </svg>
    </span>
  );
}

function AppShell() {
  const location = useLocation();
  const navigate = useNavigate();
  const [theme, setTheme] = useState<ThemeChoice>(getSavedTheme);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [globalQuery, setGlobalQuery] = useState("");
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  const drawerCloseRef = useRef<HTMLButtonElement>(null);
  const searchInputRef = useRef<HTMLInputElement>(null);
  const mainRef = useRef<HTMLElement>(null);

  const isWorkspace = location.pathname === "/graph";
  const isDepartmentsSubroute =
    location.pathname.startsWith("/departments") ||
    location.pathname === "/people" ||
    location.pathname === "/laboratories" ||
    location.pathname === "/programs";

  useEffect(() => {
    const path = location.pathname;
    const titles: Record<string, string> = {
      "/": "Overview",
      "/departments": "Departments",
      "/organizations": "Clubs & Organizations",
      "/graph": "Knowledge Graph",
      "/timetable": "Timetable",
      "/calendar": "Academic Calendar",
      "/about": "About",
      "/people": "People",
      "/laboratories": "Laboratories",
      "/programs": "Programs",
      "/data-quality": "Data quality",
    };
    const prefix =
      titles[path] ??
      (path.startsWith("/entities/") ? "Record details" : "Page not found");
    document.title = `${prefix} · INFONET`;
  }, [location.pathname]);

  useEffect(() => {
    if (typeof window.scrollTo === "function") {
      try {
        window.scrollTo(0, 0);
      } catch {
        /* jsdom does not implement scrollTo */
      }
    }
  }, [location.pathname]);

  useEffect(() => {
    const media = window.matchMedia?.("(prefers-color-scheme: dark)");
    const applyTheme = () => {
      const resolved =
        theme === "system" ? (media?.matches ? "dark" : "light") : theme;
      document.documentElement.dataset.theme = resolved;
      document.documentElement.style.colorScheme = resolved;
    };
    applyTheme();
    if (theme === "system") media?.addEventListener("change", applyTheme);
    return () => media?.removeEventListener("change", applyTheme);
  }, [theme]);

  useEffect(() => {
    const onShortcut = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        searchInputRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onShortcut);
    return () => window.removeEventListener("keydown", onShortcut);
  }, []);

  useEffect(() => {
    if (!drawerOpen) return;
    drawerCloseRef.current?.focus();
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setDrawerOpen(false);
        menuButtonRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [drawerOpen]);

  const changeTheme = (value: ThemeChoice) => {
    setTheme(value);
    try {
      if (value === "system") localStorage.removeItem("infonet-theme");
      else localStorage.setItem("infonet-theme", value);
    } catch {
      /* Storage unavailable; session theme still applies. */
    }
  };

  const handleGlobalSearch = (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = globalQuery.trim();
    if (!trimmed) return;
    navigate(`/people?q=${encodeURIComponent(trimmed)}`);
  };

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>

      <aside className="sidebar" aria-label="Primary sidebar">
        <NavLink to="/" className="brand-lockup">
          <BrandCrest />
          <span className="brand-wordmark">INFONET</span>
        </NavLink>

        <nav className="sidebar-nav" aria-label="Main navigation">
          {navItems.map(({ to, label, end, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) => {
                const active =
                  isActive || (to === "/departments" && isDepartmentsSubroute);
                return `sidebar-link ${active ? "active" : ""}`;
              }}
            >
              <Icon size={17} aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-sit-card">
            <GraduationCap size={18} aria-hidden="true" />
            <div>
              <strong>SIT</strong>
              <span>Information System</span>
            </div>
          </div>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              ref={menuButtonRef}
              type="button"
              className="mobile-menu-btn"
              aria-expanded={drawerOpen}
              aria-controls="mobile-nav-drawer"
              aria-label="Open navigation menu"
              onClick={() => setDrawerOpen(true)}
            >
              <Menu size={18} aria-hidden="true" />
            </button>

            <form
              className="topbar-search"
              role="search"
              onSubmit={handleGlobalSearch}
            >
              <Search size={15} aria-hidden="true" />
              <input
                ref={searchInputRef}
                type="search"
                value={globalQuery}
                onChange={(event) => setGlobalQuery(event.target.value)}
                placeholder="Search people, departments, or clubs..."
                aria-label="Search institutional directory"
              />
              <kbd className="kbd-hint" aria-hidden="true">
                ⌘K
              </kbd>
            </form>
          </div>

          <div className="topbar-right">
            <label className="theme-select-wrap">
              <span className="sr-only">Color theme</span>
              <select
                className="theme-select"
                aria-label="Color theme"
                value={theme}
                onChange={(event) =>
                  changeTheme(event.target.value as ThemeChoice)
                }
              >
                <option value="light">Light</option>
                <option value="dark">Dark</option>
                <option value="system">System</option>
              </select>
            </label>
          </div>
        </header>

        {drawerOpen && (
          <>
            <div
              className="drawer-scrim"
              onClick={() => {
                setDrawerOpen(false);
                menuButtonRef.current?.focus();
              }}
              aria-hidden="true"
            />
            <div
              id="mobile-nav-drawer"
              className="mobile-drawer"
              role="dialog"
              aria-modal="true"
              aria-label="Primary navigation"
            >
              <div className="mobile-drawer-header">
                <div className="brand-lockup" style={{ padding: 0 }}>
                  <BrandCrest />
                  <span className="brand-wordmark">INFONET</span>
                </div>
                <button
                  ref={drawerCloseRef}
                  type="button"
                  className="icon-btn"
                  aria-label="Close navigation menu"
                  onClick={() => {
                    setDrawerOpen(false);
                    menuButtonRef.current?.focus();
                  }}
                >
                  <X size={16} />
                </button>
              </div>
              <nav className="mobile-drawer-nav" aria-label="Mobile navigation">
                {navItems.map(({ to, label, end, icon: Icon }) => (
                  <NavLink
                    key={to}
                    to={to}
                    end={end}
                    onClick={() => setDrawerOpen(false)}
                    className={({ isActive }) => {
                      const active =
                        isActive ||
                        (to === "/departments" && isDepartmentsSubroute);
                      return `mobile-drawer-link ${active ? "active" : ""}`;
                    }}
                  >
                    <Icon size={17} aria-hidden="true" />
                    <span>{label}</span>
                  </NavLink>
                ))}
              </nav>
              <div className="mobile-drawer-footer">
                <label>
                  <span className="rail-heading">Color theme</span>
                  <select
                    className="theme-select"
                    style={{ width: "100%", marginTop: "0.25rem" }}
                    aria-label="Mobile color theme"
                    value={theme}
                    onChange={(event) =>
                      changeTheme(event.target.value as ThemeChoice)
                    }
                  >
                    <option value="light">Light</option>
                    <option value="dark">Dark</option>
                    <option value="system">System</option>
                  </select>
                </label>
              </div>
            </div>
          </>
        )}

        <main
          id="main-content"
          ref={mainRef}
          className="main-content"
          tabIndex={-1}
        >
          {isWorkspace ? (
            <Routes>
              <Route path="/graph" element={<GraphPage />} />
            </Routes>
          ) : (
            <div className="page-container">
              <Routes>
                <Route path="/" element={<OverviewPage />} />
                <Route path="/departments" element={<DepartmentsPage />} />
                <Route path="/people" element={<DirectoryPage kind="people" />} />
                <Route
                  path="/laboratories"
                  element={<DirectoryPage kind="labs" />}
                />
                <Route
                  path="/programs"
                  element={<DirectoryPage kind="programs" />}
                />
                <Route path="/organizations" element={<OrganizationsPage />} />
                <Route path="/entities/:id" element={<EntityPage />} />
                <Route path="/timetable" element={<TimetablePage />} />
                <Route path="/calendar" element={<AcademicCalendarPage />} />
                <Route path="/data-quality" element={<DataQualityPage />} />
                <Route path="/about" element={<AboutPage />} />
                <Route path="*" element={<NotFound />} />
              </Routes>
            </div>
          )}
        </main>

        {!isWorkspace && (
          <footer className="site-footer">
            <div className="site-footer-inner">
              <span>
                INFONET · {SIT_IDENTITY.name} · {SIT_IDENTITY.accreditation}
              </span>
              <div className="footer-links">
                <NavLink to="/about">About INFONET</NavLink>
              </div>
            </div>
          </footer>
        )}
      </div>
    </div>
  );
}

/* ── Overview (Modernist Institutional Portal Home) ── */
const OVERVIEW_PREVIEW_YEAR = 2026;
const OVERVIEW_PREVIEW_MONTH = 10; // November 2026 (0-indexed)

function OverviewPage() {
  const summaryRes = useResource(
    (signal) => api.summary(signal),
    "overview-summary",
  );
  const data = summaryRes.data;
  const [selectedDay, setSelectedDay] = useState(21);

  const novemberEvents = useMemo(
    () =>
      ACADEMIC_CALENDAR_EVENTS.filter((evt) =>
        evt.startDate.startsWith("2026-11-"),
      ),
    [],
  );

  const eventDaysInNov = useMemo(() => {
    const days = new Set<number>();
    for (const evt of novemberEvents) {
      const start = Number(evt.startDate.slice(8, 10));
      const end = evt.endDate.startsWith("2026-11-")
        ? Number(evt.endDate.slice(8, 10))
        : 30;
      for (let d = start; d <= end; d += 1) days.add(d);
    }
    return days;
  }, [novemberEvents]);

  const selectedIso = `2026-11-${String(selectedDay).padStart(2, "0")}`;
  const selectedEvents = useMemo(
    () =>
      ACADEMIC_CALENDAR_EVENTS.filter(
        (evt) => evt.startDate <= selectedIso && selectedIso <= evt.endDate,
      ),
    [selectedIso],
  );
  const featuredEvent = selectedEvents[0] ?? novemberEvents[0];

  const miniDays = useMemo(() => {
    const firstWeekday = new Date(
      OVERVIEW_PREVIEW_YEAR,
      OVERVIEW_PREVIEW_MONTH,
      1,
    ).getDay();
    const totalDays = new Date(
      OVERVIEW_PREVIEW_YEAR,
      OVERVIEW_PREVIEW_MONTH + 1,
      0,
    ).getDate();
    const cells: Array<{ day: number; inMonth: boolean }> = [];
    for (let i = 0; i < firstWeekday; i += 1) {
      cells.push({ day: 0, inMonth: false });
    }
    for (let d = 1; d <= totalDays; d += 1) {
      cells.push({ day: d, inMonth: true });
    }
    return cells;
  }, []);

  const orgCount = data
    ? data.counts.clubs + data.counts.student_organizations
    : null;

  return (
    <>
      <section className="overview-hero" aria-labelledby="overview-title">
        <div>
          <h1 id="overview-title">
            {data?.institution?.name ?? SIT_IDENTITY.name}
          </h1>
          <p>
            Explore the institutional knowledge graph and discover verified
            connections across academic departments, faculty, laboratories,
            programs, and student organizations.
          </p>
          <div className="overview-hero-actions">
            <NavLink to="/graph" className="btn btn-primary">
              Open Knowledge Graph <ArrowRight size={15} aria-hidden="true" />
            </NavLink>
            <NavLink to="/departments" className="btn">
              Browse Departments
            </NavLink>
            {data?.institution?.source_url && (
              <a
                href={data.institution.source_url}
                target="_blank"
                rel="noreferrer"
                className="inline-link"
              >
                View institution source{" "}
                <ExternalLink size={13} aria-hidden="true" />
              </a>
            )}
          </div>
        </div>

        <div className="overview-hero-meta">
          <strong>{SIT_IDENTITY.trust}</strong>
          <span>
            <MapPin
              size={14}
              aria-hidden="true"
              style={{
                display: "inline",
                verticalAlign: "-2px",
                marginRight: "0.35rem",
              }}
            />
            {SIT_IDENTITY.addressLine1}, {SIT_IDENTITY.addressLine2}
          </span>
          <span>{SIT_IDENTITY.accreditation}</span>
        </div>
      </section>

      <section className="metric-strip" aria-label="Institutional counts">
        <NavLink to="/people" className="metric-tile">
          <span className="metric-tile-icon" aria-hidden="true">
            <Users size={20} />
          </span>
          <div>
            <div className="metric-tile-value">
              {data ? data.counts.people : "—"}
            </div>
            <div className="metric-tile-label">People</div>
          </div>
        </NavLink>

        <NavLink to="/departments" className="metric-tile">
          <span className="metric-tile-icon" aria-hidden="true">
            <Building2 size={20} />
          </span>
          <div>
            <div className="metric-tile-value">
              {data ? data.department_count : "—"}
            </div>
            <div className="metric-tile-label">Departments</div>
          </div>
        </NavLink>

        <NavLink to="/organizations" className="metric-tile">
          <span className="metric-tile-icon" aria-hidden="true">
            <Compass size={20} />
          </span>
          <div>
            <div className="metric-tile-value">{orgCount ?? "—"}</div>
            <div className="metric-tile-label">Clubs &amp; Organizations</div>
          </div>
        </NavLink>

        <NavLink to="/graph" className="metric-tile">
          <span className="metric-tile-icon" aria-hidden="true">
            <Share2 size={20} />
          </span>
          <div>
            <div className="metric-tile-value">
              {data ? data.counts.relationships : "—"}
            </div>
            <div className="metric-tile-label">Relationships</div>
          </div>
        </NavLink>
      </section>

      <div className="overview-grid-2">
        <section className="card" aria-labelledby="directories-card-title">
          <div className="card-header">
            <h2 id="directories-card-title">Institutional Directories</h2>
            <NavLink to="/departments" className="inline-link">
              View all <ArrowRight size={13} aria-hidden="true" />
            </NavLink>
          </div>
          <ul className="activity-list">
            <li>
              <NavLink to="/departments" className="activity-row">
                <span className="activity-row-main">
                  <span className="activity-row-icon" aria-hidden="true">
                    <Building2 size={16} />
                  </span>
                  <span>
                    <strong>Academic Departments</strong>
                    <span>
                      {data
                        ? `${data.department_count} departments indexed`
                        : "Browse SIT departments"}
                    </span>
                  </span>
                </span>
                <ArrowRight size={14} aria-hidden="true" />
              </NavLink>
            </li>
            <li>
              <NavLink to="/people" className="activity-row">
                <span className="activity-row-main">
                  <span className="activity-row-icon" aria-hidden="true">
                    <Users size={16} />
                  </span>
                  <span>
                    <strong>Faculty &amp; Staff</strong>
                    <span>
                      {data
                        ? `${data.counts.faculty} faculty · ${data.counts.support_staff} support staff`
                        : "Directory of institutional members"}
                    </span>
                  </span>
                </span>
                <ArrowRight size={14} aria-hidden="true" />
              </NavLink>
            </li>
            <li>
              <NavLink to="/laboratories" className="activity-row">
                <span className="activity-row-main">
                  <span className="activity-row-icon" aria-hidden="true">
                    <Database size={16} />
                  </span>
                  <span>
                    <strong>Laboratories &amp; Facilities</strong>
                    <span>
                      {data
                        ? `${data.counts.laboratories} labs · ${data.counts.facilities} facilities`
                        : "Research & teaching spaces"}
                    </span>
                  </span>
                </span>
                <ArrowRight size={14} aria-hidden="true" />
              </NavLink>
            </li>
            <li>
              <NavLink to="/programs" className="activity-row">
                <span className="activity-row-main">
                  <span className="activity-row-icon" aria-hidden="true">
                    <GraduationCap size={16} />
                  </span>
                  <span>
                    <strong>Degree Programs</strong>
                    <span>
                      {data
                        ? `${data.counts.programs} programs · ${data.counts.specializations} specializations`
                        : "UG, PG & doctoral programs"}
                    </span>
                  </span>
                </span>
                <ArrowRight size={14} aria-hidden="true" />
              </NavLink>
            </li>
          </ul>
        </section>

        <section className="card" aria-labelledby="calendar-card-title">
          <div className="card-header">
            <h2 id="calendar-card-title">Academic Calendar</h2>
            <NavLink to="/calendar" className="inline-link">
              View calendar <ArrowRight size={13} aria-hidden="true" />
            </NavLink>
          </div>

          <div className="mini-cal-split">
            <div>
              <div
                style={{
                  fontSize: "var(--text-meta)",
                  fontWeight: 600,
                  marginBottom: "var(--space-2)",
                }}
              >
                November 2026
              </div>
              <div className="mini-cal-grid" role="grid" aria-label="November 2026 preview">
                {["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"].map((d) => (
                  <span key={d} className="mini-cal-head">
                    {d}
                  </span>
                ))}
                {miniDays.map((cell, idx) =>
                  cell.inMonth ? (
                    <button
                      key={cell.day}
                      type="button"
                      onClick={() => setSelectedDay(cell.day)}
                      className={`mini-cal-day ${
                        selectedDay === cell.day ? "is-selected" : ""
                      } ${eventDaysInNov.has(cell.day) ? "has-event" : ""}`}
                      aria-label={`November ${cell.day}, 2026`}
                      aria-pressed={selectedDay === cell.day}
                    >
                      {cell.day}
                    </button>
                  ) : (
                    <span
                      key={`pad-${idx}`}
                      className="mini-cal-day is-outside"
                      aria-hidden="true"
                    />
                  ),
                )}
              </div>
            </div>

            <div className="mini-cal-feature">
              <span
                style={{
                  fontSize: "var(--text-label)",
                  color: "var(--accent)",
                  fontWeight: 600,
                }}
              >
                {selectedIso}
              </span>
              {featuredEvent ? (
                <>
                  <strong style={{ fontSize: "var(--text-ui)" }}>
                    {featuredEvent.title}
                  </strong>
                  <span
                    style={{
                      fontSize: "var(--text-label)",
                      color: "var(--ink-2)",
                    }}
                  >
                    {featuredEvent.category} · {ACADEMIC_CALENDAR_META.source}
                  </span>
                </>
              ) : (
                <span
                  style={{
                    fontSize: "var(--text-label)",
                    color: "var(--ink-2)",
                  }}
                >
                  No scheduled SIMS entry on this date.
                </span>
              )}
              <div style={{ marginTop: "var(--space-2)" }}>
                <NavLink to="/calendar" className="btn btn-sm">
                  View details <ArrowRight size={12} aria-hidden="true" />
                </NavLink>
              </div>
            </div>
          </div>
        </section>
      </div>

      <div className="overview-grid-bottom">
        <section className="card" aria-labelledby="graph-callout-title">
          <div className="graph-preview-card">
            <div>
              <h2
                id="graph-callout-title"
                style={{ margin: "0 0 var(--space-2)", fontSize: "var(--text-section)" }}
              >
                Knowledge Graph
              </h2>
              <p
                className="tabular"
                style={{
                  margin: "0 0 var(--space-4)",
                  fontSize: "var(--text-meta)",
                  color: "var(--ink-2)",
                }}
              >
                {data
                  ? `Explore ${data.counts.relationships} recorded relationships across ${data.department_count} departments, ${data.counts.people} people, ${data.counts.clubs} clubs, and ${data.counts.events} events.`
                  : "Explore connected institutional entities and relationships in the interactive knowledge graph."}
              </p>
              <NavLink to="/graph" className="btn btn-primary">
                Open Graph <ArrowRight size={14} aria-hidden="true" />
              </NavLink>
            </div>

            <svg
              className="graph-preview-svg"
              viewBox="0 0 280 140"
              aria-hidden="true"
            >
              <g stroke="currentColor" strokeOpacity="0.18" strokeWidth="1.5">
                <line x1="88" y1="68" x2="152" y2="42" />
                <line x1="88" y1="68" x2="162" y2="96" />
                <line x1="88" y1="68" x2="42" y2="40" />
                <line x1="152" y1="42" x2="226" y2="54" />
                <line x1="162" y1="96" x2="226" y2="54" />
                <line x1="162" y1="96" x2="218" y2="112" />
              </g>
              <circle cx="88" cy="68" r="14" fill="#356FEA" />
              <text
                x="88"
                y="72"
                textAnchor="middle"
                fontSize="9"
                fontWeight="700"
                fill="#FFFFFF"
              >
                SIT
              </text>
              <circle cx="152" cy="42" r="9" fill="#4B6A88" />
              <circle cx="162" cy="96" r="9" fill="#269B72" />
              <circle cx="42" cy="40" r="7" fill="#6D5CAE" />
              <circle cx="226" cy="54" r="8" fill="#B26B27" />
              <circle cx="218" cy="112" r="7" fill="#2E7D8B" />
            </svg>
          </div>
        </section>

        <section className="card" aria-labelledby="quick-links-title">
          <div className="card-header">
            <h2 id="quick-links-title">Quick Links</h2>
          </div>
          <ul className="quick-links-list">
            <li>
              <NavLink to="/people">
                <Users size={15} aria-hidden="true" />
                <span>People</span>
              </NavLink>
            </li>
            <li>
              <NavLink to="/programs">
                <GraduationCap size={15} aria-hidden="true" />
                <span>Programs</span>
              </NavLink>
            </li>
            <li>
              <NavLink to="/laboratories">
                <Database size={15} aria-hidden="true" />
                <span>Laboratories</span>
              </NavLink>
            </li>
            <li>
              <NavLink to="/timetable">
                <Clock size={15} aria-hidden="true" />
                <span>Academic Timetable</span>
              </NavLink>
            </li>
            <li>
              <NavLink to="/about">
                <Info size={15} aria-hidden="true" />
                <span>About INFONET</span>
              </NavLink>
            </li>
          </ul>
        </section>
      </div>
    </>
  );
}

/* ── Departments (Section 10.2) ── */
function DepartmentsPage() {
  const { data, error, loading, retry } = useResource(
    (signal) => api.summary(signal),
    "departments-summary",
  );
  const [search, setSearch] = useState("");

  const filtered = useMemo(() => {
    const list = data?.departments ?? [];
    const q = search.trim().toLowerCase();
    if (!q) return list;
    return list.filter(
      (d) =>
        (d.name ?? "").toLowerCase().includes(q) ||
        (d.description ?? "").toLowerCase().includes(q),
    );
  }, [data, search]);

  if (loading) {
    return (
      <>
        <PageHeader title="Departments" />
        <LoadingBlock label="Loading departments" rows={4} />
      </>
    );
  }
  if (error) {
    return (
      <>
        <PageHeader title="Departments" />
        <ErrorBlock error={error} retry={retry} />
      </>
    );
  }
  if (!data || data.departments.length === 0) {
    return (
      <>
        <PageHeader title="Departments" />
        <UnavailableBlock
          title="No department records available"
          detail="Department records are not available in the current INFONET dataset."
          links={[
            { label: "People", to: "/people" },
            { label: "Laboratories", to: "/laboratories" },
            { label: "Programs", to: "/programs" },
          ]}
        />
      </>
    );
  }

  // Single-department rule (Section 10.2): render its record directly when count === 1
  if (data.departments.length === 1 && data.departments[0].id) {
    return <DepartmentRecordLoader id={data.departments[0].id} />;
  }

  return (
    <>
      <PageHeader
        title="Departments"
        description="Academic departments represented in the live INFONET dataset."
      />
      <div className="toolbar">
        <div className="search-box">
          <Search size={16} aria-hidden="true" />
          <input
            aria-label="Search departments"
            placeholder="Filter departments…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          {search && (
            <button
              type="button"
              className="btn btn-sm"
              aria-label="Clear department search"
              onClick={() => setSearch("")}
            >
              <X size={13} />
            </button>
          )}
        </div>
      </div>

      <div className="result-bar">
        <span className="tabular">
          Showing {filtered.length} of {data.departments.length} departments
        </span>
      </div>

      {filtered.length === 0 ? (
        <EmptyBlock
          title="No matching departments"
          detail="No departments match your filter."
          action={
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setSearch("")}
            >
              Clear filter
            </button>
          }
        />
      ) : (
        <div className="dept-dossier-list">
          {filtered.map((dept) => (
            <article className="dept-dossier" key={dept.id ?? dept.name}>
              <div className="dept-dossier-main">
                <h2>
                  {dept.id ? (
                    <NavLink to={`/entities/${encodeURIComponent(dept.id)}`}>
                      {dept.name ?? "Department name not recorded"}
                    </NavLink>
                  ) : (
                    dept.name ?? "Department name not recorded"
                  )}
                </h2>
                <p>
                  {dept.description ??
                    "No narrative description is recorded for this department in the current dataset."}
                </p>
                <div className="dept-dossier-links">
                  {dept.id && (
                    <NavLink
                      className="btn btn-sm btn-primary"
                      to={`/entities/${encodeURIComponent(dept.id)}`}
                    >
                      Open department record
                    </NavLink>
                  )}
                  {dept.id && (
                    <NavLink
                      className="inline-link"
                      to={`/graph?entity=${encodeURIComponent(dept.id)}`}
                    >
                      View in knowledge graph
                    </NavLink>
                  )}
                  {dept.source_url && (
                    <a
                      href={dept.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-link"
                    >
                      Department source
                    </a>
                  )}
                </div>
              </div>

              <div>
                <table
                  className="dept-facts-table"
                  aria-label={`${dept.name ?? "Department"} dataset summary`}
                >
                  <tbody>
                    <tr>
                      <th scope="row">Affiliated people</th>
                      <td>{dept.counts.people}</td>
                    </tr>
                    <tr>
                      <th scope="row">Academic programs</th>
                      <td>{dept.counts.programs}</td>
                    </tr>
                    <tr>
                      <th scope="row">Laboratories</th>
                      <td>{dept.counts.laboratories}</td>
                    </tr>
                    <tr>
                      <th scope="row">Facilities</th>
                      <td>{dept.counts.facilities}</td>
                    </tr>
                    <tr>
                      <th scope="row">Specializations</th>
                      <td>{dept.counts.specializations}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </article>
          ))}
        </div>
      )}
    </>
  );
}

function DepartmentRecordLoader({ id }: { id: string }) {
  const { data, error, loading, retry } = useResource(
    (signal) => api.entity(id, signal),
    `department:${id}`,
  );
  if (loading) return <LoadingBlock label="Loading department record" rows={6} />;
  if (error) return <ErrorBlock error={error} retry={retry} />;
  if (!data) return null;
  return <EntityDetailView data={data} showBreadcrumb={false} />;
}

/* ── People, Laboratories & Programs Directories (Section 10.3) ── */
type DirectoryKind = "people" | "labs" | "programs";
const directoryConfig: Record<
  DirectoryKind,
  { title: string; description: string }
> = {
  people: {
    title: "People",
    description: "People recorded across the INFONET institutional dataset.",
  },
  labs: {
    title: "Laboratories",
    description: "Laboratories recorded in the institutional dataset.",
  },
  programs: {
    title: "Programs",
    description:
      "Academic programs recorded in the dataset, with unresolved source conflicts preserved separately.",
  },
};

function DirectoryPage({ kind }: { kind: DirectoryKind }) {
  const [searchParams, setSearchParams] = useSearchParams();
  const [input, setInput] = useState(searchParams.get("q") ?? "");
  const [category, setCategory] = useState(searchParams.get("category") ?? "");
  const [roleTitle, setRoleTitle] = useState(searchParams.get("role_title") ?? "");
  const [level, setLevel] = useState(searchParams.get("level") ?? "");
  const [page, setPage] = useState(Number(searchParams.get("page") ?? "0") || 0);
  const [composing, setComposing] = useState(false);

  const query = useDebounced(input.trim());
  const pageSize = 15;

  const filterFacets = useResource(
    (signal) => api.people({ limit: 1 }, signal),
    "people-filter-facets",
    kind === "people",
  );

  const syncUrl = (next: {
    q?: string;
    category?: string;
    role_title?: string;
    level?: string;
    page?: number;
  }) => {
    const params = new URLSearchParams();
    if (next.q) params.set("q", next.q);
    if (next.category) params.set("category", next.category);
    if (next.role_title) params.set("role_title", next.role_title);
    if (next.level) params.set("level", next.level);
    if (next.page && next.page > 0) params.set("page", String(next.page));
    setSearchParams(params, { replace: true });
  };

  const loader = (signal: AbortSignal) =>
    kind === "people"
      ? api.people(
          {
            q: query,
            category: category || undefined,
            role_title: roleTitle || undefined,
            limit: pageSize,
            offset: page * pageSize,
          },
          signal,
        )
      : kind === "labs"
        ? api.laboratories(
            { q: query, limit: pageSize, offset: page * pageSize },
            signal,
          )
        : api.programs(
            {
              q: query,
              level: level || undefined,
              limit: pageSize,
              offset: page * pageSize,
            },
            signal,
          );

  const { data, error, loading, retry } = useResource<PageResult<EntitySummary>>(
    loader,
    `${kind}:${query}:${category}:${roleTitle}:${level}:${page}`,
    !composing,
  );

  const config = directoryConfig[kind];
  const hasFilters = Boolean(input || category || roleTitle || level);

  const clearAll = () => {
    setInput("");
    setCategory("");
    setRoleTitle("");
    setLevel("");
    setPage(0);
    setSearchParams({}, { replace: true });
  };

  return (
    <>
      <Breadcrumbs
        items={[
          { label: "Departments", to: "/departments" },
          { label: config.title },
        ]}
      />
      <PageHeader title={config.title} description={config.description} />

      {kind === "programs" &&
        data?.items.some((item) =>
          Boolean(item.conflict || item.attributes.conflict_group),
        ) && (
          <DataNotice tone="caution" title="Conflicting records are preserved">
            Both evening-program records remain listed separately. The available
            source data does not resolve their level or duration disagreement.
          </DataNotice>
        )}

      <div className="toolbar">
        <div className="search-box">
          <Search size={16} aria-hidden="true" />
          <input
            aria-label={`Search ${config.title.toLowerCase()}`}
            value={input}
            onCompositionStart={() => setComposing(true)}
            onCompositionEnd={(e) => {
              setComposing(false);
              setInput(e.currentTarget.value);
            }}
            onChange={(e) => {
              const val = e.target.value;
              setInput(val);
              setPage(0);
              syncUrl({ q: val.trim(), category, role_title: roleTitle, level, page: 0 });
            }}
            placeholder={`Search ${config.title.toLowerCase()}…`}
          />
          {input && (
            <button
              type="button"
              className="btn btn-sm"
              aria-label={`Clear ${config.title.toLowerCase()} search`}
              onClick={() => {
                setInput("");
                setPage(0);
                syncUrl({ category, role_title: roleTitle, level, page: 0 });
              }}
            >
              <X size={13} />
            </button>
          )}
        </div>

        {kind === "people" && (
          <>
            <label>
              <span className="sr-only">Filter by category</span>
              <select
                className="filter-select"
                value={category}
                onChange={(e) => {
                  const val = e.target.value;
                  setCategory(val);
                  setPage(0);
                  syncUrl({ q: input.trim(), category: val, role_title: roleTitle, page: 0 });
                }}
              >
                <option value="">All categories</option>
                {Object.keys(
                  filterFacets.data?.facets.person_category ?? {},
                ).map((value) => (
                  <option value={value} key={value}>
                    {value}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span className="sr-only">Filter by role title</span>
              <select
                className="filter-select"
                value={roleTitle}
                onChange={(e) => {
                  const val = e.target.value;
                  setRoleTitle(val);
                  setPage(0);
                  syncUrl({ q: input.trim(), category, role_title: val, page: 0 });
                }}
              >
                <option value="">All role titles</option>
                {[
                  ...new Set([
                    ...(roleTitle ? [roleTitle] : []),
                    ...Object.keys(filterFacets.data?.facets.role_title ?? {}),
                  ]),
                ].map((value) => (
                  <option value={value} key={value}>
                    {value}
                  </option>
                ))}
              </select>
            </label>
          </>
        )}

        {kind === "programs" && (
          <label>
            <span className="sr-only">Filter by level</span>
            <select
              className="filter-select"
              value={level}
              onChange={(e) => {
                const val = e.target.value;
                setLevel(val);
                setPage(0);
                syncUrl({ q: input.trim(), level: val, page: 0 });
              }}
            >
              <option value="">All levels</option>
              <option value="UG">Undergraduate (UG)</option>
              <option value="PG">Postgraduate (PG)</option>
              <option value="Research">Research</option>
            </select>
          </label>
        )}
      </div>

      <div className="result-bar" aria-live="polite">
        <span className="tabular">
          {data ? (
            <>
              <strong>{data.total}</strong> records
              {query ? ` matching “${query}”` : ""}
            </>
          ) : (
            "Searching dataset…"
          )}
        </span>
        {hasFilters && (
          <button type="button" className="btn btn-sm" onClick={clearAll}>
            Clear filters
          </button>
        )}
      </div>

      {loading && <LoadingBlock label={`Loading ${config.title.toLowerCase()}`} rows={8} />}
      {Boolean(error) && !loading && <ErrorBlock error={error} retry={retry} />}

      {data && !loading && data.items.length === 0 && (
        <EmptyBlock
          title="No matching records"
          detail="Try a different search or clear the selected filters."
          action={
            hasFilters ? (
              <button type="button" className="btn btn-sm" onClick={clearAll}>
                Clear filters
              </button>
            ) : undefined
          }
        />
      )}

      {data && !loading && data.items.length > 0 && (
        <>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Name</th>
                  {kind === "people" && (
                    <>
                      <th scope="col">Role title</th>
                      <th scope="col">Category</th>
                    </>
                  )}
                  {kind === "programs" && (
                    <>
                      <th scope="col">Level</th>
                      <th scope="col">Duration</th>
                    </>
                  )}
                  {kind === "labs" && <th scope="col">Details</th>}
                </tr>
              </thead>
              <tbody>
                {data.items.map((item) => {
                  const attr = item.attributes;
                  const conflict = Boolean(item.conflict || attr.conflict_group);
                  return (
                    <tr key={item.id}>
                      <td>
                        <NavLink
                          className="table-entity-link"
                          to={`/entities/${encodeURIComponent(item.id)}`}
                        >
                          {item.name}
                        </NavLink>
                        {conflict && (
                          <div className="compact-meta" style={{ marginTop: "0.25rem" }}>
                            Conflict · both records retained
                          </div>
                        )}
                      </td>
                      {kind === "people" && (
                        <>
                          <td>
                            {attr.role_title ? (
                              String(attr.role_title)
                            ) : (
                              <span className="compact-meta">Not recorded</span>
                            )}
                          </td>
                          <td>
                            {attr.person_category ? (
                              String(attr.person_category)
                            ) : (
                              <span className="compact-meta">Not recorded</span>
                            )}
                          </td>
                        </>
                      )}
                      {kind === "programs" && (
                        <>
                          <td>
                            {attr.level ? (
                              String(attr.level)
                            ) : (
                              <span className="compact-meta">Not recorded</span>
                            )}
                          </td>
                          <td className="tabular">
                            {attr.duration ? (
                              String(attr.duration)
                            ) : (
                              <span className="compact-meta">Not recorded</span>
                            )}
                          </td>
                        </>
                      )}
                      {kind === "labs" && (
                        <td>
                          {attr.description ? (
                            String(attr.description)
                          ) : (
                            <span className="compact-meta">Not recorded</span>
                          )}
                        </td>
                      )}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <ul className="mobile-directory-list">
            {data.items.map((item) => {
              const attr = item.attributes;
              const conflict = Boolean(item.conflict || attr.conflict_group);
              return (
                <li className="mobile-directory-item" key={item.id}>
                  <NavLink
                    className="table-entity-link"
                    to={`/entities/${encodeURIComponent(item.id)}`}
                  >
                    {item.name}
                  </NavLink>
                  <div className="mobile-directory-fields">
                    {kind === "people" && (
                      <>
                        <span>
                          Role: {String(attr.role_title ?? "Not recorded")}
                        </span>
                        <span>
                          Category:{" "}
                          {String(attr.person_category ?? "Not recorded")}
                        </span>
                      </>
                    )}
                    {kind === "programs" && (
                      <span>
                        {[attr.level, attr.duration]
                          .filter(Boolean)
                          .join(" · ") || "Program details not recorded"}
                      </span>
                    )}
                    {conflict && (
                      <span className="compact-meta">
                        Conflict · both records retained
                      </span>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        </>
      )}

      {data && data.total > pageSize && (
        <div className="pagination-bar">
          <span className="tabular">
            Showing {page * pageSize + 1}–
            {Math.min((page + 1) * pageSize, data.total)} of {data.total}
          </span>
          <div className="pagination-controls">
            <button
              type="button"
              className="btn btn-sm"
              disabled={page === 0}
              onClick={() => {
                const next = Math.max(0, page - 1);
                setPage(next);
                syncUrl({ q: input.trim(), category, role_title: roleTitle, level, page: next });
              }}
            >
              Previous
            </button>
            <span className="tabular">Page {page + 1}</span>
            <button
              type="button"
              className="btn btn-sm"
              disabled={(page + 1) * pageSize >= data.total}
              onClick={() => {
                const next = page + 1;
                setPage(next);
                syncUrl({ q: input.trim(), category, role_title: roleTitle, level, page: next });
              }}
            >
              Next
            </button>
          </div>
        </div>
      )}
    </>
  );
}

/* ── Entity & Department Detail View (Section 10.2 & 10.4) ── */
function EntityPage() {
  const { id = "" } = useParams();
  const { data, error, loading, retry } = useResource(
    (signal) => api.entity(id, signal),
    `entity:${id}`,
  );
  if (loading) {
    return <LoadingBlock label="Loading record details" rows={6} />;
  }
  if (error) {
    return <ErrorBlock error={error} retry={retry} />;
  }
  if (!data) return null;
  return <EntityDetailView data={data} showBreadcrumb />;
}

function EntityDetailView({
  data,
  showBreadcrumb,
}: {
  data: EntityDetail;
  showBreadcrumb: boolean;
}) {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const e = data.entity;
  const isDepartment = e.type === "Department";
  const isOrganization =
    e.type === "Club" || e.type === "StudentOrganization";
  const hiddenOrgDescriptionFields = new Set([
    "description",
    "short_description",
    "detailed_description",
  ]);
  const activeTab = searchParams.get("tab") ?? "overview";
  const [deptPeopleFilter, setDeptPeopleFilter] = useState("");

  const importantPersonFields = [
    "role_title",
    "directory_category",
    "person_category",
  ];
  const attrEntries = Object.entries(e.attributes).filter(
    ([key, value]) =>
      !(isOrganization && hiddenOrgDescriptionFields.has(key)) &&
      value !== "" &&
      (value !== null ||
        (e.type === "Person" && importantPersonFields.includes(key))),
  );

  const groupedRelated = Object.entries(data.related).filter(
    ([, entities]) => entities.length > 0,
  );
  const allRelated = groupedRelated.flatMap(([group, entities]) =>
    entities.map((item) => ({ group, item })),
  );

  const missing = [
    ...new Set([...(e.missing_fields ?? []), ...(e.absent_attributes ?? [])]),
  ];

  const parentRoute =
    e.type === "Person"
      ? { label: "People", to: "/people" }
      : e.type === "Laboratory"
        ? { label: "Laboratories", to: "/laboratories" }
        : e.type === "Program"
          ? { label: "Programs", to: "/programs" }
          : { label: "Departments", to: "/departments" };

  const deptPeople = useMemo(
    () => data.related.people ?? [],
    [data.related.people],
  );
  const deptPrograms = data.related.programs ?? [];
  const deptLabs = data.related.laboratories ?? [];
  const filteredDeptPeople = useMemo(() => {
    const q = deptPeopleFilter.trim().toLowerCase();
    if (!q) return deptPeople;
    return deptPeople.filter((p) =>
      (p.entity_name ?? p.name ?? "").toLowerCase().includes(q),
    );
  }, [deptPeople, deptPeopleFilter]);

  const setTab = (tab: string) => {
    setSearchParams(tab === "overview" ? {} : { tab }, { replace: true });
  };

  return (
    <>
      {showBreadcrumb && (
        <Breadcrumbs items={[parentRoute, { label: e.name }]} />
      )}

      <PageHeader
        title={e.name}
        actions={
          <>
            <EntityMark type={e.type} />
            <NavLink
              className="btn btn-sm"
              to={`/graph?entity=${encodeURIComponent(e.id)}`}
            >
              View in knowledge graph
            </NavLink>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => navigate(-1)}
            >
              Back
            </button>
          </>
        }
      />

      {e.type === "Program" &&
        (e.attributes.conflict_group ||
          data.observations.some(
            (o) => o.observation_type === "ProgramConflict",
          )) && (
          <DataNotice tone="caution" title="Unresolved source conflict">
            This program is one of two preserved evening-program records.
            Neither entry is treated as authoritative.
          </DataNotice>
        )}

      {isDepartment && (
        <nav className="local-tabs" aria-label="Department sections">
          {[
            { id: "overview", label: "Overview" },
            { id: "people", label: `People (${deptPeople.length})` },
            { id: "programs", label: `Programs (${deptPrograms.length})` },
            { id: "laboratories", label: `Laboratories (${deptLabs.length})` },
            { id: "relationships", label: `Relationships (${allRelated.length})` },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              className={`local-tab ${activeTab === tab.id ? "active" : ""}`}
              style={{ background: "transparent", borderTop: 0, borderLeft: 0, borderRight: 0 }}
              aria-current={activeTab === tab.id ? "page" : undefined}
              onClick={() => setTab(tab.id)}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      )}

      <div className="layout-split">
        <div className="layout-main">
          {(!isDepartment || activeTab === "overview") && (
            <RuledSection id="record-attributes" title="Available information">
              {attrEntries.length > 0 ? (
                <dl className="field-list">
                  {attrEntries.map(([key, value]) => (
                    <div className="field-row" key={key}>
                      <dt>{humanize(key)}</dt>
                      <dd>
                        {value == null ? (
                          <span className="compact-meta">Not available</span>
                        ) : key.endsWith("_url") ? (
                          <a
                            href={String(value)}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-link"
                          >
                            Open stored link
                          </a>
                        ) : (
                          String(value)
                        )}
                      </dd>
                    </div>
                  ))}
                </dl>
              ) : (
                <EmptyBlock
                  title="No attributes recorded"
                  detail="The current API response does not include additional fields for this entity."
                />
              )}
              {missing.length > 0 && (
                <p className="compact-meta" style={{ marginTop: "0.75rem" }}>
                  Not recorded: {missing.map(humanize).join(", ")}
                </p>
              )}
            </RuledSection>
          )}

          {isDepartment && activeTab === "people" && (
            <RuledSection id="dept-people" title="People">
              <div className="toolbar">
                <div className="search-box">
                  <Search size={16} aria-hidden="true" />
                  <input
                    aria-label="Filter department people"
                    placeholder="Filter people by name…"
                    value={deptPeopleFilter}
                    onChange={(ev) => setDeptPeopleFilter(ev.target.value)}
                  />
                </div>
              </div>
              {filteredDeptPeople.length === 0 ? (
                <EmptyBlock
                  title="No people recorded"
                  detail="No affiliated people matched in this department."
                />
              ) : (
                <ul className="compact-list">
                  {filteredDeptPeople.map((p, idx) => {
                    const pid = p.entity_id ?? p.id;
                    return (
                      <li key={`${pid}-${idx}`}>
                        {pid ? (
                          <NavLink to={`/entities/${encodeURIComponent(pid)}`}>
                            {p.entity_name ?? p.name ?? pid}
                          </NavLink>
                        ) : (
                          <span>{p.entity_name ?? p.name ?? "Person"}</span>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
            </RuledSection>
          )}

          {isDepartment && activeTab === "programs" && (
            <RuledSection id="dept-programs" title="Programs">
              {deptPrograms.length === 0 ? (
                <EmptyBlock
                  title="No programs recorded"
                  detail="No program relationships are recorded for this department."
                />
              ) : (
                <ul className="compact-list">
                  {deptPrograms.map((p, idx) => {
                    const pid = p.entity_id ?? p.id;
                    return (
                      <li key={`${pid}-${idx}`}>
                        {pid ? (
                          <NavLink to={`/entities/${encodeURIComponent(pid)}`}>
                            {p.entity_name ?? p.name ?? pid}
                          </NavLink>
                        ) : (
                          <span>{p.entity_name ?? p.name ?? "Program"}</span>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
            </RuledSection>
          )}

          {isDepartment && activeTab === "laboratories" && (
            <RuledSection id="dept-labs" title="Laboratories">
              {deptLabs.length === 0 ? (
                <EmptyBlock
                  title="No laboratories recorded"
                  detail="No laboratory relationships are recorded for this department."
                />
              ) : (
                <ul className="compact-list">
                  {deptLabs.map((l, idx) => {
                    const lid = l.entity_id ?? l.id;
                    return (
                      <li key={`${lid}-${idx}`}>
                        {lid ? (
                          <NavLink to={`/entities/${encodeURIComponent(lid)}`}>
                            {l.entity_name ?? l.name ?? lid}
                          </NavLink>
                        ) : (
                          <span>{l.entity_name ?? l.name ?? "Laboratory"}</span>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
            </RuledSection>
          )}

          {(!isDepartment || activeTab === "relationships" || activeTab === "overview") &&
            groupedRelated.length > 0 && (
              <RuledSection id="record-relationships" title="Relationships">
                {groupedRelated.map(([group, entities]) => (
                  <div className="rel-group" key={group}>
                    <h3>
                      {humanize(group)} ({entities.length})
                    </h3>
                    <ul className="compact-list">
                      {entities.map((item, idx) => {
                        const entityId = item.entity_id ?? item.id;
                        const relType =
                          item.rel_type ?? item.type_name ?? group.toUpperCase();
                        return (
                          <li key={`${entityId}-${idx}`}>
                            <span>
                              <span className="compact-meta">
                                {humanize(relType)} ({item.direction}) →{" "}
                              </span>
                              {entityId ? (
                                <NavLink
                                  to={`/entities/${encodeURIComponent(entityId)}`}
                                >
                                  {item.entity_name ?? item.name ?? entityId}
                                </NavLink>
                              ) : (
                                item.entity_name ??
                                item.name ??
                                "Linked entity name not provided"
                              )}
                            </span>
                          </li>
                        );
                      })}
                    </ul>
                  </div>
                ))}
              </RuledSection>
            )}
        </div>

        <aside className="layout-rail" aria-label="Record details">
          <div className="rail-block">
            <h2 className="rail-heading">Entity ID</h2>
            <CopyIdButton id={e.id} />
          </div>

          <div className="rail-block">
            <h2 className="rail-heading">Provenance</h2>
            <dl className="rail-kv">
              {data.provenance.source_url && (
                <div>
                  <dt>Source URL</dt>
                  <dd>
                    <a
                      href={data.provenance.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-link"
                    >
                      Open source
                    </a>
                  </dd>
                </div>
              )}
              {data.provenance.source_section && (
                <div>
                  <dt>Source section</dt>
                  <dd>{data.provenance.source_section}</dd>
                </div>
              )}
            </dl>
            {Object.values(data.provenance).every((v) => v == null) && (
              <p className="compact-meta">No provenance values supplied.</p>
            )}
            <details className="technical-disclosure">
              <summary>Record details</summary>
              <dl className="rail-kv" style={{ marginTop: "0.5rem" }}>
                {Object.entries(data.provenance)
                  .filter(([, value]) => value !== null && value !== undefined)
                  .map(([key, value]) => (
                    <div key={key}>
                      <dt>{humanize(key)}</dt>
                      <dd>{String(value)}</dd>
                    </div>
                  ))}
              </dl>
            </details>
          </div>

          {data.observations.length > 0 && (
            <div className="rail-block">
              <h2 className="rail-heading">Observations</h2>
              {data.observations.map((obs) => (
                <div className="observation-item" key={obs.id}>
                  <strong style={{ display: "block" }}>
                    {humanize(obs.observation_type)}
                  </strong>
                  <p className="compact-meta" style={{ margin: "0.25rem 0 0" }}>
                    {obs.source_evidence ??
                      obs.program_name ??
                      "Source observation returned by the API."}
                  </p>
                  {obs.members?.map((member) => (
                    <div key={member.id} style={{ marginTop: "0.4rem" }}>
                      <NavLink
                        className="inline-link"
                        to={`/entities/${encodeURIComponent(member.id)}`}
                      >
                        Open preserved record
                      </NavLink>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          )}
        </aside>
      </div>
    </>
  );
}

/* ── Clubs & Organizations (Institutional Directory) ── */
function formatOrgKind(kind: unknown): string {
  if (kind === "professional_student_chapter") return "Professional Student Chapter";
  if (kind === "student_organization") return "Independent Student Organization";
  if (kind === "club") return "Club";
  return typeof kind === "string" && kind ? humanize(kind) : "Not recorded";
}

function formatOrgCategory(category: unknown): string {
  if (category === "multiple_categories_pending_review") {
    return "Multiple categories (pending review)";
  }
  return typeof category === "string" && category ? humanize(category) : "Not recorded";
}

function OrganizationDirectorySection({
  id,
  title,
  description,
  items,
  emptyLabel,
}: {
  id: string;
  title: string;
  description: string;
  items: EntitySummary[];
  emptyLabel: string;
}) {
  return (
    <section className="ruled-section" aria-labelledby={id}>
      <div className="section-header">
        <div>
          <h2 id={id}>{title}</h2>
          <p className="compact-meta" style={{ margin: "0.25rem 0 0" }}>
            {description}
          </p>
        </div>
        <span className="pill-badge tabular">
          {items.length} {items.length === 1 ? "entity" : "entities"}
        </span>
      </div>

      {items.length === 0 ? (
        <p className="compact-meta" style={{ margin: 0 }}>
          {emptyLabel}
        </p>
      ) : (
        <>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Organization</th>
                  <th scope="col">Type</th>
                  <th scope="col">Kind</th>
                  <th scope="col">Category</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => {
                  const attr = item.attributes;
                  return (
                    <tr key={item.id}>
                      <td>
                        <NavLink
                          className="table-entity-link"
                          to={`/entities/${encodeURIComponent(item.id)}`}
                        >
                          {item.name}
                        </NavLink>
                      </td>
                      <td>
                        <EntityMark type={item.type} />
                      </td>
                      <td>{formatOrgKind(attr.organization_kind)}</td>
                      <td>{formatOrgCategory(attr.category)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <ul className="mobile-directory-list">
            {items.map((item) => {
              const attr = item.attributes;
              return (
                <li className="mobile-directory-item" key={item.id}>
                  <NavLink
                    className="table-entity-link"
                    to={`/entities/${encodeURIComponent(item.id)}`}
                  >
                    {item.name}
                  </NavLink>
                  <div className="mobile-directory-fields">
                    <EntityMark type={item.type} />
                    <span>{formatOrgKind(attr.organization_kind)}</span>
                    <span>{formatOrgCategory(attr.category)}</span>
                  </div>
                </li>
              );
            })}
          </ul>
        </>
      )}
    </section>
  );
}

function OrganizationsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [input, setInput] = useState(searchParams.get("q") ?? "");
  const [kindFilter, setKindFilter] = useState(searchParams.get("kind") ?? "");
  const [categoryFilter, setCategoryFilter] = useState(
    searchParams.get("category") ?? "",
  );
  const [composing, setComposing] = useState(false);

  const query = useDebounced(input.trim());

  const { data, error, loading, retry } = useResource(
    (signal) =>
      api.directory(
        "Organization",
        { q: query || undefined, limit: 100 },
        signal,
      ),
    `organizations:${query}`,
    !composing,
  );

  const syncUrl = (next: { q?: string; kind?: string; category?: string }) => {
    const params = new URLSearchParams();
    if (next.q) params.set("q", next.q);
    if (next.kind) params.set("kind", next.kind);
    if (next.category) params.set("category", next.category);
    setSearchParams(params, { replace: true });
  };

  const kindOptions = useMemo(() => {
    const values = new Set<string>();
    if (kindFilter) values.add(kindFilter);
    for (const item of data?.items ?? []) {
      const k = item.attributes.organization_kind;
      if (typeof k === "string" && k) values.add(k);
    }
    return [...values].sort();
  }, [data, kindFilter]);

  const categoryOptions = useMemo(() => {
    const values = new Set<string>();
    if (categoryFilter) values.add(categoryFilter);
    for (const item of data?.items ?? []) {
      const c = item.attributes.category;
      if (typeof c === "string" && c) values.add(c);
    }
    return [...values].sort();
  }, [data, categoryFilter]);

  const filteredItems = useMemo(() => {
    const items = data?.items ?? [];
    return items.filter((item) => {
      const k = String(item.attributes.organization_kind ?? "");
      const c = String(item.attributes.category ?? "");
      if (kindFilter && k !== kindFilter) return false;
      if (categoryFilter && c !== categoryFilter) return false;
      return true;
    });
  }, [data, kindFilter, categoryFilter]);

  const groupedItems = useMemo(() => {
    const groups: Record<OrganizationGroup, EntitySummary[]> = {
      club: [],
      professional_chapter: [],
      independent_student_organization: [],
    };
    const needsReview: EntitySummary[] = [];
    const seenIds = new Set<string>();

    for (const item of filteredItems) {
      if (seenIds.has(item.id)) continue;
      seenIds.add(item.id);
      const classification = classifyOrganization(item);
      if (classification.needsReview) {
        needsReview.push(item);
      } else {
        groups[classification.group].push(item);
      }
    }

    return { groups, needsReview };
  }, [filteredItems]);

  const hasFilters = Boolean(input || kindFilter || categoryFilter);

  const clearAll = () => {
    setInput("");
    setKindFilter("");
    setCategoryFilter("");
    setSearchParams({}, { replace: true });
  };

  return (
    <>
      <PageHeader
        title="Clubs & Organizations"
        description="Student clubs, professional student chapters, and independent student organizations listed in INFONET."
      />

      <div className="toolbar">
        <div className="search-box">
          <Search size={16} aria-hidden="true" />
          <input
            aria-label="Search clubs and organizations"
            value={input}
            onCompositionStart={() => setComposing(true)}
            onCompositionEnd={(e) => {
              setComposing(false);
              setInput(e.currentTarget.value);
            }}
            onChange={(e) => {
              const val = e.target.value;
              setInput(val);
              syncUrl({ q: val.trim(), kind: kindFilter, category: categoryFilter });
            }}
            placeholder="Search clubs & organizations…"
          />
          {input && (
            <button
              type="button"
              className="btn btn-sm"
              aria-label="Clear organization search"
              onClick={() => {
                setInput("");
                syncUrl({ kind: kindFilter, category: categoryFilter });
              }}
            >
              <X size={13} />
            </button>
          )}
        </div>

        <label>
          <span className="sr-only">Filter by organization kind</span>
          <select
            className="filter-select"
            aria-label="Filter by organization kind"
            value={kindFilter}
            onChange={(e) => {
              const val = e.target.value;
              setKindFilter(val);
              syncUrl({ q: input.trim(), kind: val, category: categoryFilter });
            }}
          >
            <option value="">All kinds</option>
            {kindOptions.map((val) => (
              <option key={val} value={val}>
                {formatOrgKind(val)}
              </option>
            ))}
          </select>
        </label>

        <label>
          <span className="sr-only">Filter by category</span>
          <select
            className="filter-select"
            aria-label="Filter by category"
            value={categoryFilter}
            onChange={(e) => {
              const val = e.target.value;
              setCategoryFilter(val);
              syncUrl({ q: input.trim(), kind: kindFilter, category: val });
            }}
          >
            <option value="">All categories</option>
            {categoryOptions.map((val) => (
              <option key={val} value={val}>
                {formatOrgCategory(val)}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="result-bar" aria-live="polite">
        <span className="tabular">
          {data ? (
            <>
              Showing <strong>{filteredItems.length}</strong> of{" "}
              <strong>{data.total}</strong> organizations
              {query ? ` matching “${query}”` : ""}
            </>
          ) : (
            "Loading organizations…"
          )}
        </span>
        {hasFilters && (
          <button type="button" className="btn btn-sm" onClick={clearAll}>
            Clear filters
          </button>
        )}
      </div>

      {loading && (
        <LoadingBlock label="Loading clubs and organizations" rows={8} />
      )}
      {Boolean(error) && !loading && <ErrorBlock error={error} retry={retry} />}

      {data && !loading && data.total === 0 && !hasFilters && (
        <UnavailableBlock
          title="Club and student organization information isn’t available in INFONET yet"
          detail="The current INFONET dataset contains no club or student organization records."
          links={[
            { label: "Departments", to: "/departments" },
            { label: "Knowledge Graph", to: "/graph" },
            { label: "About · Coverage", to: "/about#coverage" },
          ]}
        />
      )}

      {data && !loading && (data.total > 0 || hasFilters) && filteredItems.length === 0 && (
        <EmptyBlock
          title="No matching organizations"
          detail="Try a different search term or clear the selected kind and category filters."
          action={
            hasFilters ? (
              <button type="button" className="btn btn-sm" onClick={clearAll}>
                Clear filters
              </button>
            ) : undefined
          }
        />
      )}

      {data && !loading && filteredItems.length > 0 && (
        <>
          {ORGANIZATION_SECTION_META.map((section) => (
            <OrganizationDirectorySection
              key={section.group}
              id={section.id}
              title={section.title}
              description={section.description}
              items={groupedItems.groups[section.group]}
              emptyLabel={section.emptyLabel}
            />
          ))}

          {groupedItems.needsReview.length > 0 && (
            <OrganizationDirectorySection
              id="unclassified-orgs-section-title"
              title="Pending Classification Review"
              description="Organizations whose existing records lack a confident club, professional chapter, or independent student organization classification."
              items={groupedItems.needsReview}
              emptyLabel=""
            />
          )}
        </>
      )}
    </>
  );
}

/* ── Timetable & Academic Calendar (Sections 10.7 & 10.8, Branch B) ── */
function TimetablePage() {
  return (
    <>
      <PageHeader
        title="Timetable"
        description="Class and laboratory schedules, when published in INFONET."
      />
      <UnavailableBlock
        title="No timetable data available"
        detail="Timetable information isn't available in INFONET yet. No schedule entries are shown."
        links={[
          { label: "Departments", to: "/departments" },
          { label: "Overview", to: "/" },
          { label: "About · Coverage", to: "/about#coverage" },
        ]}
      />
    </>
  );
}

const FULL_MONTH_NAMES = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];
const WEEKDAYS_MON_SUN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

const CATEGORY_CLASS: Record<CalendarCategory, string> = {
  "Academic Events": "cal-cat-academic",
  Examinations: "cal-cat-exam",
  Tests: "cal-cat-test",
  Reviews: "cal-cat-review",
  Holidays: "cal-cat-holiday",
  Deadlines: "cal-cat-deadline",
  Meetings: "cal-cat-meeting",
  "Cultural Events": "cal-cat-cultural",
  "Compensatory Tests": "cal-cat-compensatory",
  Other: "cal-cat-other",
};

function isValidIsoDate(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const [y, m, d] = value.split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d));
  return (
    dt.getUTCFullYear() === y &&
    dt.getUTCMonth() === m - 1 &&
    dt.getUTCDate() === d
  );
}

function getTodayAsiaKolkata(): string {
  try {
    const formatted = new Intl.DateTimeFormat("en-CA", {
      timeZone: "Asia/Kolkata",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).format(new Date());
    if (isValidIsoDate(formatted)) return formatted;
  } catch {
    /* Fallback to local date if Intl timezone formatting is unavailable */
  }
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function toIsoDate(year: number, monthZeroBased: number, day: number): string {
  const dt = new Date(Date.UTC(year, monthZeroBased, day));
  const y = dt.getUTCFullYear();
  const m = String(dt.getUTCMonth() + 1).padStart(2, "0");
  const d = String(dt.getUTCDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function diffDaysInclusive(startIso: string, endIso: string): number {
  const [sy, sm, sd] = startIso.split("-").map(Number);
  const [ey, em, ed] = endIso.split("-").map(Number);
  const sMs = Date.UTC(sy, sm - 1, sd);
  const eMs = Date.UTC(ey, em - 1, ed);
  return Math.round((eMs - sMs) / 86400000) + 1;
}

function formatShortDate(iso: string): string {
  if (!isValidIsoDate(iso)) return iso;
  const [y, m, d] = iso.split("-").map(Number);
  return `${d} ${FULL_MONTH_NAMES[m - 1].slice(0, 3)} ${y}`;
}

function AcademicCalendarPage() {
  const todayIso = useMemo(() => getTodayAsiaKolkata(), []);
  const initialDate =
    todayIso >= ACADEMIC_CALENDAR_META.rangeStart &&
    todayIso <= ACADEMIC_CALENDAR_META.rangeEnd
      ? todayIso
      : ACADEMIC_CALENDAR_META.rangeStart;

  const [viewYear, setViewYear] = useState(() => Number(initialDate.slice(0, 4)));
  const [viewMonth, setViewMonth] = useState(
    () => Number(initialDate.slice(5, 7)) - 1,
  );
  const [selectedDate, setSelectedDate] = useState<string>(initialDate);
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);
  const [activeCategories, setActiveCategories] = useState<CalendarCategory[]>(
    [],
  );

  const validEvents = useMemo(
    () =>
      ACADEMIC_CALENDAR_EVENTS.filter(
        (ev) =>
          isValidIsoDate(ev.startDate) &&
          isValidIsoDate(ev.endDate) &&
          ev.startDate <= ev.endDate,
      ),
    [],
  );

  const availableCategories = useMemo(() => {
    const present = new Set(validEvents.map((ev) => ev.category));
    return CALENDAR_CATEGORY_ORDER.filter((cat) => present.has(cat));
  }, [validEvents]);

  const visibleEvents = useMemo(() => {
    if (activeCategories.length === 0) return validEvents;
    return validEvents.filter((ev) => activeCategories.includes(ev.category));
  }, [validEvents, activeCategories]);

  const calendarCells = useMemo(() => {
    const firstOfMonth = new Date(Date.UTC(viewYear, viewMonth, 1));
    const dayOfWeekMon0 = (firstOfMonth.getUTCDay() + 6) % 7; // Monday = 0 .. Sunday = 6
    const daysInMonth = new Date(Date.UTC(viewYear, viewMonth + 1, 0)).getUTCDate();
    const totalCells = Math.ceil((dayOfWeekMon0 + daysInMonth) / 7) * 7;

    const cells: {
      iso: string;
      dayNum: number;
      inMonth: boolean;
      events: AcademicCalendarEvent[];
    }[] = [];

    for (let i = 0; i < totalCells; i += 1) {
      const dayOffset = i - dayOfWeekMon0 + 1;
      const iso = toIsoDate(viewYear, viewMonth, dayOffset);
      const dt = new Date(
        Date.UTC(
          Number(iso.slice(0, 4)),
          Number(iso.slice(5, 7)) - 1,
          Number(iso.slice(8, 10)),
        ),
      );
      const inMonth =
        dt.getUTCFullYear() === viewYear && dt.getUTCMonth() === viewMonth;
      const events = visibleEvents.filter(
        (ev) => ev.startDate <= iso && iso <= ev.endDate,
      );
      cells.push({
        iso,
        dayNum: dt.getUTCDate(),
        inMonth,
        events,
      });
    }
    return cells;
  }, [viewYear, viewMonth, visibleEvents]);

  const selectedDateEvents = useMemo(
    () =>
      visibleEvents.filter(
        (ev) => ev.startDate <= selectedDate && selectedDate <= ev.endDate,
      ),
    [visibleEvents, selectedDate],
  );

  const selectedEvent = useMemo(
    () =>
      selectedDateEvents.find((ev) => ev.id === selectedEventId) ??
      selectedDateEvents[0] ??
      null,
    [selectedDateEvents, selectedEventId],
  );

  const goPrevMonth = () => {
    if (viewMonth === 0) {
      setViewYear((y) => y - 1);
      setViewMonth(11);
    } else {
      setViewMonth((m) => m - 1);
    }
  };

  const goNextMonth = () => {
    if (viewMonth === 11) {
      setViewYear((y) => y + 1);
      setViewMonth(0);
    } else {
      setViewMonth((m) => m + 1);
    }
  };

  const goToday = () => {
    setViewYear(Number(todayIso.slice(0, 4)));
    setViewMonth(Number(todayIso.slice(5, 7)) - 1);
    setSelectedDate(todayIso);
    setSelectedEventId(null);
  };

  const toggleCategory = (cat: CalendarCategory) => {
    setActiveCategories((current) =>
      current.includes(cat)
        ? current.filter((item) => item !== cat)
        : [...current, cat],
    );
  };

  return (
    <>
      <PageHeader
        title="Academic Calendar"
        description={`${ACADEMIC_CALENDAR_META.title} · ${formatShortDate(ACADEMIC_CALENDAR_META.rangeStart)} – ${formatShortDate(ACADEMIC_CALENDAR_META.rangeEnd)} · Source: ${ACADEMIC_CALENDAR_META.source} (Updated ${ACADEMIC_CALENDAR_META.lastUpdated})`}
      />

      <div className="cal-toolbar">
        <div className="cal-month-nav" role="group" aria-label="Month navigation">
          <button
            type="button"
            className="btn btn-sm"
            aria-label="Previous month"
            onClick={goPrevMonth}
          >
            Previous
          </button>
          <h2 className="cal-month-heading">
            {FULL_MONTH_NAMES[viewMonth]} {viewYear}
          </h2>
          <button
            type="button"
            className="btn btn-sm"
            aria-label="Next month"
            onClick={goNextMonth}
          >
            Next
          </button>
        </div>

        <div className="cal-month-nav">
          <button type="button" className="btn btn-sm" onClick={goToday}>
            Today
          </button>
          {activeCategories.length > 0 && (
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setActiveCategories([])}
            >
              Show all categories
            </button>
          )}
        </div>
      </div>

      <div className="cal-filters" role="group" aria-label="Filter calendar by category">
        <button
          type="button"
          className="cal-filter-chip"
          aria-pressed={activeCategories.length === 0}
          onClick={() => setActiveCategories([])}
        >
          All ({validEvents.length})
        </button>
        {availableCategories.map((cat) => (
          <button
            key={cat}
            type="button"
            className="cal-filter-chip"
            aria-pressed={activeCategories.includes(cat)}
            onClick={() => toggleCategory(cat)}
          >
            <span
              className={`cal-dot ${CATEGORY_CLASS[cat]}`}
              style={{ backgroundColor: "currentColor" }}
              aria-hidden="true"
            />
            {cat}
          </button>
        ))}
      </div>

      <div className="layout-split">
        <div className="layout-main">
          <div className="cal-grid-wrap" role="region" aria-label="Monthly calendar">
            <div className="cal-weekdays" aria-hidden="true">
              {WEEKDAYS_MON_SUN.map((day) => (
                <div className="cal-weekday" key={day}>
                  {day}
                </div>
              ))}
            </div>
            <div className="cal-grid">
              {calendarCells.map((cell) => {
                const isToday = cell.iso === todayIso;
                const isSelected = cell.iso === selectedDate;
                return (
                  <div
                    key={cell.iso}
                    role="button"
                    tabIndex={0}
                    aria-label={`${formatShortDate(cell.iso)}, ${cell.events.length} events`}
                    aria-pressed={isSelected}
                    className={[
                      "cal-cell",
                      !cell.inMonth ? "cal-cell-outside" : "",
                      isToday ? "cal-cell-today" : "",
                      isSelected ? "cal-cell-selected" : "",
                    ]
                      .filter(Boolean)
                      .join(" ")}
                    onClick={() => {
                      setSelectedDate(cell.iso);
                      setSelectedEventId(cell.events[0]?.id ?? null);
                      if (!cell.inMonth) {
                        setViewYear(Number(cell.iso.slice(0, 4)));
                        setViewMonth(Number(cell.iso.slice(5, 7)) - 1);
                      }
                    }}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        setSelectedDate(cell.iso);
                        setSelectedEventId(cell.events[0]?.id ?? null);
                      }
                    }}
                  >
                    <div className="cal-cell-head">
                      <span className="cal-day-num">{cell.dayNum}</span>
                      {isToday && <span className="cal-today-tag">Today</span>}
                    </div>

                    <div className="cal-events-stack">
                      {cell.events.map((ev) => {
                        const spanDays = ev.isMultiDay
                          ? diffDaysInclusive(ev.startDate, ev.endDate)
                          : 1;
                        const dayIndex = ev.isMultiDay
                          ? diffDaysInclusive(ev.startDate, cell.iso)
                          : 1;
                        return (
                          <button
                            key={ev.id}
                            type="button"
                            className={`cal-event-pill ${CATEGORY_CLASS[ev.category]} ${
                              selectedEvent?.id === ev.id && isSelected ? "is-selected" : ""
                            }`}
                            title={ev.title}
                            onClick={(e) => {
                              e.stopPropagation();
                              setSelectedDate(cell.iso);
                              setSelectedEventId(ev.id);
                            }}
                          >
                            {ev.isMultiDay ? `[${dayIndex}/${spanDays}] ` : ""}
                            {ev.title}
                          </button>
                        );
                      })}
                    </div>

                    {cell.events.length > 0 && (
                      <div className="cal-mobile-dots" aria-hidden="true">
                        {cell.events.map((ev) => (
                          <span
                            key={ev.id}
                            className={`cal-dot ${CATEGORY_CLASS[ev.category]}`}
                            style={{ backgroundColor: "currentColor" }}
                          />
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        <aside className="layout-rail" aria-label="Selected date schedule">
          <h2 className="rail-heading">
            {formatShortDate(selectedDate)}
          </h2>
          {selectedDateEvents.length === 0 ? (
            <p className="compact-meta">
              No academic calendar entries scheduled on this date for the active
              filters.
            </p>
          ) : (
            <div style={{ marginTop: "0.75rem" }}>
              {selectedDateEvents.map((ev) => {
                const isActive = selectedEvent?.id === ev.id;
                return (
                  <article
                    key={ev.id}
                    className={`cal-detail-card ${isActive ? "is-active" : ""}`}
                  >
                    <span
                      className={`status-tag ${CATEGORY_CLASS[ev.category]}`}
                      style={{ marginBottom: "0.4rem" }}
                    >
                      {ev.category}
                    </span>
                    <h3
                      style={{
                        margin: "0 0 0.5rem",
                        fontSize: "0.95rem",
                        lineHeight: 1.35,
                      }}
                    >
                      <button
                        type="button"
                        style={{
                          background: "transparent",
                          border: 0,
                          padding: 0,
                          textAlign: "left",
                          fontWeight: 600,
                          color: "var(--ink)",
                        }}
                        onClick={() => setSelectedEventId(ev.id)}
                      >
                        {ev.title}
                      </button>
                    </h3>
                    <dl className="rail-kv">
                      <div>
                        <dt>Schedule</dt>
                        <dd className="tabular">
                          {ev.isMultiDay
                            ? `${formatShortDate(ev.startDate)} – ${formatShortDate(ev.endDate)} (${diffDaysInclusive(ev.startDate, ev.endDate)} days)`
                            : `${formatShortDate(ev.startDate)} (Single day)`}
                        </dd>
                      </div>
                      {ev.semesters && (
                        <div>
                          <dt>Semesters</dt>
                          <dd>{ev.semesters}</dd>
                        </div>
                      )}
                      {ev.departments && (
                        <div>
                          <dt>Departments</dt>
                          <dd>{ev.departments}</dd>
                        </div>
                      )}
                      <div>
                        <dt>Source</dt>
                        <dd>{ev.source}</dd>
                      </div>
                    </dl>
                  </article>
                );
              })}
            </div>
          )}
        </aside>
      </div>
    </>
  );
}

/* ── Data Quality & About (Section 10.9) ── */
function DataQualityPage() {
  const { data, error, loading, retry } = useResource(
    (signal) => api.dataQuality(signal),
    "quality",
  );
  return (
    <>
      <PageHeader
        title="Data quality"
        description="Open questions, source limitations, and review status returned by the INFONET API."
        actions={
          data ? (
            <span className="status-tag tabular">
              {data.total} open items
            </span>
          ) : undefined
        }
      />
      <DataNotice>
        INFONET preserves source limitations and unresolved conflicts rather
        than overwriting them.
      </DataNotice>
      {loading && <LoadingBlock label="Loading data-quality items" rows={5} />}
      {Boolean(error) && !loading && <ErrorBlock error={error} retry={retry} />}
      {data && data.items.length === 0 && (
        <EmptyBlock
          title="No data-quality items returned"
          detail="The live API returned no quality items."
        />
      )}
      {data && data.items.length > 0 && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">ID</th>
                <th scope="col">Issue</th>
                <th scope="col">Priority</th>
                <th scope="col">Related records</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((item) => (
                <tr key={item.id}>
                  <td className="mono-id">{item.id}</td>
                  <td>
                    <strong>{item.title}</strong>
                    <div className="compact-meta" style={{ marginTop: "0.25rem" }}>
                      {item.explanation}
                    </div>
                  </td>
                  <td>
                    <span className="compact-meta">{humanize(item.severity)}</span>
                  </td>
                  <td>
                    {item.entity_refs.length > 0 ? (
                      <div style={{ display: "grid", gap: "0.25rem" }}>
                        {item.entity_refs.map((ref) => (
                          <NavLink
                            key={ref}
                            className="table-entity-link mono-id"
                            to={`/entities/${encodeURIComponent(ref)}`}
                          >
                            {ref}
                          </NavLink>
                        ))}
                      </div>
                    ) : (
                      <span className="compact-meta">None</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

function AboutPage() {
  const aboutRes = useResource((signal) => api.about(signal), "about");
  const healthRes = useResource((signal) => api.health(signal), "about-health");
  const qualityRes = useResource(
    (signal) => api.dataQuality(signal),
    "about-quality",
  );

  return (
    <>
      <PageHeader
        title="About INFONET"
        description="Institutional information architecture, dataset coverage, provenance, and system status."
      />

      {aboutRes.loading && (
        <LoadingBlock label="Loading project context" rows={6} />
      )}
      {Boolean(aboutRes.error) && !aboutRes.loading && (
        <ErrorBlock error={aboutRes.error} retry={aboutRes.retry} />
      )}

      {aboutRes.data && (
        <div className="doc-layout">
          <aside className="doc-toc" aria-label="On this page">
            <h2 className="doc-toc-title">Contents</h2>
            <ul>
              <li>
                <a href="#about-infonet">About INFONET</a>
              </li>
              <li>
                <a href="#coverage">Coverage</a>
              </li>
              <li>
                <a href="#organization">How information is organized</a>
              </li>
              <li>
                <a href="#data-quality">Data quality</a>
              </li>
              <li>
                <a href="#system-status">System status</a>
              </li>
            </ul>
          </aside>

          <div className="doc-prose">
            <RuledSection id="about-infonet" title="About INFONET">
              <p>
                INFONET is a read-only institutional knowledge portal for{" "}
                {aboutRes.data.scope.institution}. It connects records across
                departments, people, academic programs, and laboratories while
                keeping source provenance and review status visible.
              </p>
              <dl className="field-list">
                <div className="field-row">
                  <dt>Institution</dt>
                  <dd>{aboutRes.data.scope.institution}</dd>
                </div>
                <div className="field-row">
                  <dt>Access mode</dt>
                  <dd>{aboutRes.data.scope.access_mode}</dd>
                </div>
                <div className="field-row">
                  <dt>Language</dt>
                  <dd>{aboutRes.data.scope.language}</dd>
                </div>
                <div className="field-row">
                  <dt>Data source</dt>
                  <dd>{aboutRes.data.scope.data_source}</dd>
                </div>
              </dl>
            </RuledSection>

            <RuledSection id="coverage" title="Coverage">
              <p>
                INFONET currently includes department records, people, academic
                programs, laboratories, facilities, specializations, and
                recorded relationships. Club and student organization records,
                class timetables, and academic calendar events are not yet
                available in the service.
              </p>
            </RuledSection>

            <RuledSection
              id="organization"
              title="How information is organized"
            >
              <p>
                Records are normalized from institutional source documents and
                connected as entities and relationships in a read-only graph.
                Every entity carries a type mark and provenance metadata so
                visitors can trace where a statement came from.
              </p>
              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  gap: "0.75rem 1.25rem",
                  marginTop: "0.75rem",
                }}
              >
                <EntityMark type="Department" />
                <EntityMark type="Person" />
                <EntityMark type="Laboratory" />
                <EntityMark type="Program" />
                <EntityMark type="Facility" />
                <EntityMark type="Specialization" />
              </div>
              <ol className="data-journey" aria-label="INFONET data pipeline">
                <li>
                  <span className="data-journey-step">01</span>
                  <strong>Source pages</strong>
                  <span>Institutional web pages and structured documents</span>
                </li>
                <li>
                  <span className="data-journey-step">02</span>
                  <strong>Normalization</strong>
                  <span>Deterministic extraction preserving conflicts</span>
                </li>
                <li>
                  <span className="data-journey-step">03</span>
                  <strong>Knowledge graph</strong>
                  <span>Connected entities and typed relationships</span>
                </li>
                <li>
                  <span className="data-journey-step">04</span>
                  <strong>Read-only API</strong>
                  <span>Validated GET endpoints with provenance</span>
                </li>
                <li>
                  <span className="data-journey-step">05</span>
                  <strong>INFONET portal</strong>
                  <span>Accessible registers, records, and graph view</span>
                </li>
              </ol>
            </RuledSection>

            <RuledSection
              id="data-quality"
              title="Data quality"
              action={
                <NavLink className="inline-link" to="/data-quality">
                  Open full data quality view
                </NavLink>
              }
            >
              <p>
                Inferred relationships and unverified claims are never promoted
                to verified facts. Known limitations and open data-quality items
                are listed below.
              </p>
              {aboutRes.data.known_limitations.length > 0 && (
                <div className="table-wrap" style={{ marginBottom: "1rem" }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th scope="col">ID</th>
                        <th scope="col">Limitation</th>
                        <th scope="col">Description</th>
                      </tr>
                    </thead>
                    <tbody>
                      {aboutRes.data.known_limitations.map((lim) => (
                        <tr key={lim.id}>
                          <td className="mono-id">{lim.id}</td>
                          <td>{lim.title}</td>
                          <td>{lim.description}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              {qualityRes.data && qualityRes.data.items.length > 0 && (
                <ul className="compact-list">
                  {qualityRes.data.items.map((item) => (
                    <li key={item.id}>
                      <span>
                        <strong className="mono-id">{item.id}</strong> ·{" "}
                        {item.title}
                      </span>
                      <span className="compact-meta">
                        {humanize(item.severity)}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </RuledSection>

            <RuledSection id="system-status" title="System status">
              {healthRes.loading && (
                <LoadingBlock label="Checking service availability" rows={2} />
              )}
              {Boolean(healthRes.error) && (
                <p>Service availability could not be checked right now.</p>
              )}
              {healthRes.data && (
                <dl className="field-list">
                  <div className="field-row">
                    <dt>Information service</dt>
                    <dd>{humanize(healthRes.data.api)}</dd>
                  </div>
                  <div className="field-row">
                    <dt>Dataset loaded</dt>
                    <dd>{healthRes.data.data_loaded ? "Yes" : "No"}</dd>
                  </div>
                </dl>
              )}
            </RuledSection>
          </div>
        </div>
      )}
    </>
  );
}

function NotFound() {
  return (
    <EmptyBlock
      title="Page not found"
      detail="The requested INFONET page could not be found."
      action={
        <div className="state-links">
          <NavLink className="btn btn-primary" to="/">
            Return to overview
          </NavLink>
          <NavLink className="inline-link" to="/departments">
            Departments
          </NavLink>
          <NavLink className="inline-link" to="/graph">
            Knowledge Graph
          </NavLink>
        </div>
      }
    />
  );
}

class AppErrorBoundary extends Component<
  { children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError(): { failed: boolean } {
    return { failed: true };
  }
  componentDidCatch(_error: Error, _info: ErrorInfo): void {
    /* Keep internal details out of the user interface. */
  }
  render(): ReactNode {
    if (this.state.failed) {
      return (
        <main className="page-container">
          <div className="state-block" role="alert">
            <h1>This view could not be displayed.</h1>
            <p>Reload INFONET to try again. No project data was changed.</p>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => window.location.reload()}
            >
              Reload page
            </button>
          </div>
        </main>
      );
    }
    return this.props.children;
  }
}

export default function App() {
  return (
    <BrowserRouter>
      <AppErrorBoundary>
        <AppShell />
      </AppErrorBoundary>
    </BrowserRouter>
  );
}
