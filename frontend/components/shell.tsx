"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Bookmark, BookOpen, Compass, History, Menu, Network, Rows3, RotateCw, X } from "lucide-react";
import { useEffect, useRef, type ReactNode } from "react";
import { useWorkspace, WorkspaceProvider } from "../lib/workspace";

const sections = [
  { href: "/", name: "Discover", icon: Compass },
  { href: "/explore", name: "Explore", icon: Network },
  { href: "/library", name: "Library", icon: BookOpen },
  { href: "/saved", name: "Saved papers", icon: Bookmark },
  { href: "/trails", name: "Research trails", icon: History },
  { href: "/benchmark", name: "Benchmark", icon: Rows3 },
];

function Logo() {
  return (
    <Link href="/" className="brand">
      <span className="brand-mark" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" width="23" height="23">
          <path d="m6.5 16.5 6-10 5.5 10m-11.5 0H18" stroke="currentColor" strokeWidth="1.35" />
          <circle cx="6.5" cy="16.5" r="2.35" fill="currentColor" />
          <circle cx="12.5" cy="6.5" r="2.35" fill="currentColor" />
          <circle cx="18" cy="16.5" r="2.35" fill="currentColor" />
        </svg>
      </span>
      ResearchGraph
    </Link>
  );
}

function Navigation({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  const { health, catalog, retryConnection } = useWorkspace();
  const status = health.state.status;
  const stats = catalog.state.status === "success" ? catalog.state.data : undefined;
  return (
    <>
      <nav aria-label="Workspace">
        {sections.map(({ href, name, icon: Icon }) => (
          <Link href={href} key={href} onClick={onNavigate} aria-current={pathname === href ? "page" : undefined}>
            <Icon size={17} strokeWidth={1.6} />
            {name}
          </Link>
        ))}
      </nav>
      <div className="sidebar-footer">
        <div className="provider"><span className="micro">EMBEDDING MODEL</span>
          <span>{stats?.embedding_model === "param2-embedding" ? "BharatGen Param 2" : stats?.embedding_model?.split("/").at(-1) ?? "Index unavailable"}</span>
          {stats && <span>{stats.indexed_papers.toLocaleString()} indexed papers</span>}
        </div>
        <div className="connection" role="status">
          <span className={`status-dot ${status}`} />
          {status === "success" ? "Backend connected" : status === "error" ? "Backend unavailable" : "Checking backend"}
          {status === "error" && (
            <button className="icon-button clean" aria-label="Retry backend connection" onClick={retryConnection}><RotateCw size={14} /></button>
          )}
        </div>
      </div>
    </>
  );
}

function Shell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const section = sections.find(({ href }) => href === pathname)?.name ?? "ResearchGraph";
  const drawer = useRef<HTMLDialogElement>(null);
  const { storageWarning } = useWorkspace();
  useEffect(() => { drawer.current?.close(); }, [pathname]);

  return (
    <div className="app-shell">
      <a className="skip-link" href="#workspace">Skip to content</a>
      <aside className="sidebar" aria-label="Application navigation"><Logo /><Navigation /></aside>
      <dialog className="nav-drawer" ref={drawer} aria-label="Workspace navigation" onClick={(event) => { if (event.target === event.currentTarget) drawer.current?.close(); }}>
        <div className="drawer-content">
          <div className="mobile-brand"><Logo /><button className="icon-button clean" aria-label="Close navigation" onClick={() => drawer.current?.close()}><X size={20} /></button></div>
          <Navigation onNavigate={() => drawer.current?.close()} />
        </div>
      </dialog>
      <div className="workspace">
        <header className="topbar">
          <button className="icon-button mobile-menu" aria-label="Open navigation" onClick={() => drawer.current?.showModal()}><Menu size={20} /></button>
          <span className="breadcrumb">Workspace <span aria-hidden="true">/</span></span>
          <span className="current-section">{section}</span>
          <span className="workspace-domain">Computer Science</span>
        </header>
        <main id="workspace">
          {storageWarning && <p className="storage-warning content-width" role="status">Browser storage is unavailable. Recent changes may be lost when this page closes.</p>}
          {children}
        </main>
      </div>
    </div>
  );
}

export function Application({ children }: { children: ReactNode }) {
  return <WorkspaceProvider><Shell>{children}</Shell></WorkspaceProvider>;
}
