import React from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Boxes,
  Briefcase,
  ChevronLeft,
  ChevronRight,
  FlaskConical,
  LayoutDashboard,
  LogOut,
  ScrollText,
  Search,
  ShieldCheck,
  Sparkles,
  UploadCloud,
  Users,
} from "lucide-react";
import { motion } from "framer-motion";
import { useAppStore } from "../store/useAppStore";
import { ThemeToggle } from "../components/ui/ThemeToggle";
import { Badge } from "../components/ui/Card";
import { authService } from "../services/authService";
import type { UserRole } from "../types/api";

interface NavItem {
  to: string;
  label: string;
  icon: React.ReactNode;
  roles: UserRole[];
}

const NAV_ITEMS: NavItem[] = [
  {
    to: "/dashboard",
    label: "Dashboard",
    icon: <LayoutDashboard className="w-[18px] h-[18px]" />,
    roles: ["recruiter", "approver", "admin", "evaluator", "operator"],
  },
  {
    to: "/resumes/upload",
    label: "Upload Resumes",
    icon: <UploadCloud className="w-[18px] h-[18px]" />,
    roles: ["recruiter", "admin"],
  },
  {
    to: "/jobs",
    label: "Jobs",
    icon: <Briefcase className="w-[18px] h-[18px]" />,
    roles: ["recruiter", "approver", "admin"],
  },
  {
    to: "/candidates",
    label: "Candidates",
    icon: <Users className="w-[18px] h-[18px]" />,
    roles: ["recruiter", "approver", "admin"],
  },
  {
    to: "/approvals",
    label: "Approvals",
    icon: <ShieldCheck className="w-[18px] h-[18px]" />,
    roles: ["recruiter", "approver", "admin"],
  },
  {
    to: "/models",
    label: "Model Registry",
    icon: <Boxes className="w-[18px] h-[18px]" />,
    roles: ["recruiter", "approver", "admin", "evaluator", "operator"],
  },
  {
    to: "/evaluation",
    label: "Evaluation",
    icon: <FlaskConical className="w-[18px] h-[18px]" />,
    roles: ["evaluator", "admin", "recruiter"],
  },
  {
    to: "/admin",
    label: "Audit & Settings",
    icon: <ScrollText className="w-[18px] h-[18px]" />,
    roles: ["admin", "approver", "evaluator", "operator"],
  },
];

export const AppLayout: React.FC = () => {
  const { user, sidebarCollapsed, toggleSidebar, clearAuth } = useAppStore();
  const location = useLocation();
  const navigate = useNavigate();

  const visibleNav = NAV_ITEMS.filter(
    (item) => !user || item.roles.includes(user.role)
  );

  const crumbs = location.pathname
    .split("/")
    .filter(Boolean)
    .map((seg, idx, arr) => ({
      label:
        seg.length > 14 && /^[0-9a-f-]+$/i.test(seg)
          ? `${seg.slice(0, 8)}…`
          : seg.replace(/-/g, " "),
      to: "/" + arr.slice(0, idx + 1).join("/"),
    }));

  const handleLogout = async () => {
    try {
      await authService.logout();
    } catch {
      // ignore
    } finally {
      clearAuth();
      navigate("/");
    }
  };

  return (
    <div className="min-h-screen flex bg-bg text-text">
      {/* Sidebar */}
      <aside
        aria-label="Primary navigation"
        className={`hidden md:flex flex-col border-r border-border bg-surface transition-all duration-200 ${
          sidebarCollapsed ? "w-[72px]" : "w-[244px]"
        }`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-border">
          <Link to="/" className="flex items-center gap-2.5 overflow-hidden" title="Go to Welcome Page">
            <div className="h-9 w-9 shrink-0 rounded-xl primary-gradient flex items-center justify-center text-white shadow-sm">
              <Sparkles className="w-4 h-4" />
            </div>
            {!sidebarCollapsed && (
              <div className="leading-tight">
                <span className="font-display font-bold text-sm tracking-tight block">
                  Indigo ATS
                </span>
                <span className="text-[11px] text-text-muted">Agentic Talent</span>
              </div>
            )}
          </Link>
          <button
            type="button"
            onClick={toggleSidebar}
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="p-1.5 rounded-md text-text-muted hover:text-text hover:bg-surface-2"
          >
            {sidebarCollapsed ? (
              <ChevronRight className="w-4 h-4" />
            ) : (
              <ChevronLeft className="w-4 h-4" />
            )}
          </button>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {visibleNav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-[8px] text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-primary/10 text-primary"
                    : "text-text-muted hover:text-text hover:bg-surface-2"
                }`
              }
            >
              {item.icon}
              {!sidebarCollapsed && <span>{item.label}</span>}
            </NavLink>
          ))}
        </nav>

        {!sidebarCollapsed && (
          <div className="p-4 m-3 rounded-xl bg-surface-2 border border-border">
            <p className="text-[11px] font-medium text-text-muted leading-relaxed">
              Human-in-the-loop: scores are recommendations, never automated hiring decisions.
            </p>
          </div>
        )}
      </aside>

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 h-16 border-b border-border bg-surface/80 backdrop-blur-md px-4 lg:px-8 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0 overflow-hidden">
            <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs text-text-muted capitalize truncate">
              <Link to="/dashboard" className="hover:text-text shrink-0">
                Home
              </Link>
              {crumbs.map((c) => (
                <React.Fragment key={c.to}>
                  <span className="shrink-0">/</span>
                  <Link to={c.to} className="hover:text-text truncate max-w-[130px]">
                    {c.label}
                  </Link>
                </React.Fragment>
              ))}
            </nav>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => navigate("/candidates")}
              className="hidden sm:flex items-center gap-2 h-9 px-3 rounded-[8px] border border-border bg-surface-2 text-xs text-text-muted hover:text-text"
            >
              <Search className="w-3.5 h-3.5" />
              <span>Search candidates…</span>
            </button>
            <ThemeToggle />
            {user && (
              <div className="flex items-center gap-2.5 pl-2 border-l border-border">
                <div className="text-right hidden sm:block">
                  <p className="text-xs font-semibold text-text leading-none">{user.name}</p>
                  <Badge variant="primary" className="mt-1 capitalize">
                    {user.role}
                  </Badge>
                </div>
                <button
                  type="button"
                  onClick={handleLogout}
                  aria-label="Sign out"
                  title="Sign out"
                  className="inline-flex h-9 w-9 items-center justify-center rounded-[8px] border border-border bg-surface text-text-muted hover:text-danger hover:border-danger/40"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            )}
          </div>
        </header>

        <main className="flex-1 w-full max-w-[1440px] mx-auto px-4 lg:px-8 py-6">
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18 }}
          >
            <Outlet />
          </motion.div>
        </main>

        <footer className="border-t border-border bg-surface/60 px-4 lg:px-8 py-2.5 text-center text-xs text-text-muted">
          Candidate rankings are recommendations, not verdicts. Every claim is evidence-linked; consequential decisions require authenticated human approval.
        </footer>
      </div>
    </div>
  );
};
