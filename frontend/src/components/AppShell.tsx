import { Compass, House, LogOut, Users } from "lucide-react";
import { Link, NavLink, Outlet } from "react-router-dom";

import { useCurrentUser, useAuth } from "../hooks/useAuth";
import { useQuery } from "../hooks/useApi";
import { incomingRequests } from "../lib/api";
import { cn } from "../lib/cn";
import { ErrorBoundary } from "./ErrorBoundary";
import { SearchBox } from "./SearchBox";
import { Avatar } from "./ui/Avatar";
import { Button } from "./ui/Button";

export function LogoMark({ className = "size-7" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden>
      <rect width="32" height="32" rx="8" className="fill-primary" />
      <path d="M9 21l7-10 7 10" className="fill-none stroke-white" strokeWidth="2" />
      <circle cx="9" cy="21" r="3" fill="white" />
      <circle cx="16" cy="11" r="3" fill="white" />
      <circle cx="23" cy="21" r="3" fill="white" />
    </svg>
  );
}

function NavItem({ to, end, icon, label, badge }: {
  to: string; end?: boolean; icon: React.ReactNode; label: string; badge?: number;
}) {
  return (
    <NavLink to={to} end={end}
      className={({ isActive }) => cn(
        "relative flex items-center gap-1.5 rounded-control px-3 py-2 text-sm font-medium",
        isActive ? "bg-primary-soft text-primary" : "text-muted hover:bg-slate-soft hover:text-ink")}>
      {icon}
      <span>{label}</span>
      {badge ? (
        <span className="ml-0.5 min-w-5 rounded-full bg-amber px-1.5 text-center text-xs font-semibold text-white"
              aria-label={`${badge} pending request${badge === 1 ? "" : "s"}`}>{badge}</span>
      ) : null}
    </NavLink>
  );
}

/** Header, navigation to every P0 feature, and the page area for the current route. */
export function AppShell() {
  const user = useCurrentUser();
  const { logout } = useAuth();
  // polled so the badge appears without a reload when someone sends you a request
  const incoming = useQuery("requests:in", (signal) => incomingRequests(signal), { refetchInterval: 15_000 });
  const pending = incoming.data?.length ?? 0;

  return (
    <div className="flex min-h-dvh flex-col">
      <a href="#main" className="sr-only rounded-control bg-surface px-3 py-2 focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50">
        Skip to content
      </a>
      <header className="sticky top-0 z-20 border-b border-line bg-surface">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-5 gap-y-2 px-4 py-2.5">
          <Link to="/" className="flex items-center gap-2 font-display text-lg font-semibold">
            <LogoMark /> Chanakya Connect
          </Link>
          <div className="order-last w-full md:order-none md:max-w-sm md:flex-1"><SearchBox /></div>
          <nav aria-label="Main" className="ml-auto flex items-center gap-1">
            <NavItem to="/" end icon={<House className="size-4" aria-hidden />} label="Feed" />
            <NavItem to="/network" icon={<Users className="size-4" aria-hidden />} label="Network" badge={pending} />
            <NavItem to="/discover" icon={<Compass className="size-4" aria-hidden />} label="Discover" />
          </nav>
          <div className="flex items-center gap-1">
            <Link to={`/u/${user.user_id}`} className="flex items-center gap-2 rounded-control p-1 hover:bg-slate-soft" aria-label="Your profile">
              <Avatar name={user.name} userId={user.user_id} size="sm" />
            </Link>
            <Button variant="ghost" size="sm" icon={<LogOut className="size-4" aria-hidden />} onClick={() => void logout()}>
              Log out
            </Button>
          </div>
        </div>
      </header>
      <main id="main" className="mx-auto w-full max-w-5xl flex-1 px-4 py-6">
        <ErrorBoundary><Outlet /></ErrorBoundary>
      </main>
    </div>
  );
}
