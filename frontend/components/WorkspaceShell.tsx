import Link from "next/link";
import type { ReactNode } from "react";

const navItems = [
  { href: "/", label: "Workspace" },
  { href: "/experiments", label: "Experiments" },
  { href: "/experiments/exp_muon_lifetime_demo/datasets", label: "Datasets" },
  { href: "/experiments/exp_muon_lifetime_demo/analysis", label: "Analysis" },
  { href: "/experiments/exp_muon_lifetime_demo/reports", label: "Reports" },
  { href: "/experiments/exp_muon_lifetime_demo/ppt", label: "PPT" }
];

type WorkspaceShellProps = {
  children: ReactNode;
};

export function WorkspaceShell({ children }: WorkspaceShellProps) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <strong>Educational Lab Agent</strong>
          <span>Instructor workspace</span>
        </div>
        <nav className="nav-list" aria-label="Workspace navigation">
          {navItems.map((item) => (
            <Link className="nav-link" href={item.href} key={item.href}>
              {item.label}
            </Link>
          ))}
        </nav>
      </aside>
      <div className="main-content">{children}</div>
    </div>
  );
}
