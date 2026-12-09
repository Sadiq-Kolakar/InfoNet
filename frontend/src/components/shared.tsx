import { useState } from "react";
import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { Check, Copy, Info, RefreshCw, ShieldAlert } from "lucide-react";
import { getErrorMessage } from "../api/client";
import { getEntityVisualSpec } from "../graphStyles";

export function EntityMark({
  type,
  showLabel = true,
}: {
  type: string;
  showLabel?: boolean;
}) {
  const spec = getEntityVisualSpec(type);
  return (
    <span className="entity-mark">
      <svg
        className="entity-shape"
        viewBox="0 0 16 16"
        aria-hidden="true"
        fill={spec.color}
      >
        {spec.shape === "ellipse" ? (
          <circle cx="8" cy="8" r="6" />
        ) : spec.shape === "diamond" ? (
          <polygon points="8,1 15,8 8,15 1,8" />
        ) : spec.shape === "hexagon" ? (
          <polygon points="8,1 14,4.5 14,11.5 8,15 2,11.5 2,4.5" />
        ) : spec.shape === "pentagon" ? (
          <polygon points="8,1 15,6 12,14 4,14 1,6" />
        ) : spec.shape === "octagon" ? (
          <polygon points="5,1 11,1 15,5 15,11 11,15 5,15 1,11 1,5" />
        ) : spec.shape === "round-rectangle" ? (
          <rect x="2" y="2" width="12" height="12" rx="3" />
        ) : (
          <rect x="2" y="2" width="12" height="12" />
        )}
      </svg>
      {showLabel && <span>{spec.label}</span>}
    </span>
  );
}

export function DataNotice({
  tone = "neutral",
  title,
  children,
}: {
  tone?: "neutral" | "caution";
  title?: string;
  children: ReactNode;
}) {
  return (
    <div
      className={`data-notice ${tone === "caution" ? "data-notice-caution" : ""}`}
      role="note"
    >
      {tone === "caution" ? (
        <ShieldAlert size={16} aria-hidden="true" />
      ) : (
        <Info size={16} aria-hidden="true" />
      )}
      <div>
        {title && <strong>{title}</strong>}
        <span>{children}</span>
      </div>
    </div>
  );
}

export function Breadcrumbs({
  items,
}: {
  items: { label: string; to?: string }[];
}) {
  return (
    <nav className="breadcrumbs" aria-label="Breadcrumb">
      {items.map((item, index) => (
        <span key={`${item.label}-${index}`}>
          {index > 0 && <span aria-hidden="true"> / </span>}
          {item.to ? (
            <NavLink to={item.to}>{item.label}</NavLink>
          ) : (
            <span>{item.label}</span>
          )}
        </span>
      ))}
    </nav>
  );
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="page-header">
      <div className="page-header-main">
        <h1>{title}</h1>
        {description && <p className="page-lead">{description}</p>}
      </div>
      {actions && <div className="page-header-actions">{actions}</div>}
    </header>
  );
}

export function RuledSection({
  id,
  title,
  action,
  children,
}: {
  id?: string;
  title: string;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="ruled-section" aria-labelledby={id}>
      <div className="section-header">
        <h2 id={id}>{title}</h2>
        {action}
      </div>
      {children}
    </section>
  );
}

export function LoadingBlock({
  label = "Loading",
  rows = 6,
}: {
  label?: string;
  rows?: number;
}) {
  return (
    <div role="status" aria-live="polite" aria-label={label}>
      <div className="skeleton-list">
        {Array.from({ length: rows }, (_, index) => (
          <div className="skeleton-line-row" key={index}>
            <span className="skeleton-bar" style={{ width: "42%" }} />
            <span className="skeleton-bar" style={{ width: "22%" }} />
          </div>
        ))}
      </div>
      <span className="sr-only">{label}</span>
    </div>
  );
}

export function ErrorBlock({
  error,
  retry,
  title = "Unable to load this section",
}: {
  error: unknown;
  retry: () => void;
  title?: string;
}) {
  return (
    <div className="state-block" role="alert">
      <h2>{title}</h2>
      <p>{getErrorMessage(error)}</p>
      <button type="button" className="btn btn-sm" onClick={retry}>
        <RefreshCw size={14} aria-hidden="true" /> Try again
      </button>
    </div>
  );
}

export function EmptyBlock({
  title,
  detail,
  action,
}: {
  title: string;
  detail: string;
  action?: ReactNode;
}) {
  return (
    <div className="state-block">
      <h2>{title}</h2>
      <p>{detail}</p>
      {action}
    </div>
  );
}

export function UnavailableBlock({
  title,
  detail,
  links,
}: {
  title: string;
  detail: string;
  links: { label: string; to: string }[];
}) {
  return (
    <section className="state-block">
      <h2>{title}</h2>
      <p>{detail}</p>
      <div className="state-links">
        {links.map((link) => (
          <NavLink key={link.to} className="inline-link" to={link.to}>
            {link.label}
          </NavLink>
        ))}
      </div>
    </section>
  );
}

export function CopyIdButton({ id }: { id: string }) {
  const [copied, setCopied] = useState(false);
  const handleCopy = () => {
    void navigator.clipboard?.writeText(id).then(() => {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    });
  };
  return (
    <div className="id-copy-row">
      <code className="mono-id">{id}</code>
      <button
        type="button"
        className="btn btn-sm"
        onClick={handleCopy}
        aria-label={`Copy entity ID ${id}`}
      >
        {copied ? (
          <>
            <Check size={13} aria-hidden="true" /> Copied
          </>
        ) : (
          <>
            <Copy size={13} aria-hidden="true" /> Copy
          </>
        )}
      </button>
    </div>
  );
}
