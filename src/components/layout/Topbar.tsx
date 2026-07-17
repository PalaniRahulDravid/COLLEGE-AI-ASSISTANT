import { Bell, LogOut, Moon, Search, Sun, Menu, Sparkles } from "lucide-react";
import { useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { useTheme } from "@/contexts/ThemeContext";
import { useAuth } from "@/contexts/AuthContext";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { SidebarContent } from "./Sidebar";

function initials(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((s) => s[0]?.toUpperCase() ?? "")
    .join("") || "?";
}

function roleLabel(role: string | undefined): string {
  switch (role) {
    case "SUPER_ADMIN":
      return "Super Admin";
    case "ADMIN":
      return "Admin";
    case "STUDENT":
      return "Student";
    default:
      return "Member";
  }
}

export function Topbar() {
  const { theme, toggleTheme } = useTheme();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  async function handleLogout() {
    await logout();
    navigate({ to: "/login", replace: true });
  }

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center border-b border-border bg-background/80 px-4 backdrop-blur-xl md:px-5">
      {/* Mobile-only Header Bar (< md) */}
      <div className="flex w-full items-center justify-between md:hidden">
        {/* Left: KIET AI Logo */}
        <div className="flex items-center gap-2.5">
          <div className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-brand to-brand-glow text-brand-foreground shadow-lg shadow-brand/20">
            <Sparkles className="h-4.5 w-4.5" strokeWidth={2.5} />
          </div>
          <div>
            <p className="font-display text-base leading-none text-foreground">KIET AI</p>
          </div>
        </div>

        {/* Right: Hamburger Icon with responsive Sheet */}
        <Sheet open={open} onOpenChange={setOpen}>
          <SheetTrigger asChild>
            <button
              aria-label="Open menu"
              className="grid h-10 w-10 place-items-center rounded-xl border border-border bg-surface text-muted-foreground transition-colors hover:bg-accent hover:text-foreground focus:outline-none"
            >
              <Menu className="h-5 w-5" />
            </button>
          </SheetTrigger>
          <SheetContent
            side="left"
            className="flex h-full w-72 flex-col justify-between border-r border-sidebar-border bg-sidebar p-0 text-foreground"
          >
            <div className="flex-1 overflow-y-auto">
              <SidebarContent collapsed={false} onNavItemClick={() => setOpen(false)} />
            </div>

            {/* Mobile Sidebar Footer with Account, Settings & Actions */}
            <div className="border-t border-sidebar-border bg-surface-elevated/40 p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5 min-w-0">
                  <Avatar className="h-8 w-8">
                    <AvatarFallback className="bg-brand text-brand-foreground text-xs font-semibold">
                      {initials(user?.name ?? "?")}
                    </AvatarFallback>
                  </Avatar>
                  <div className="min-w-0">
                    <p className="truncate text-xs font-medium text-foreground" title={user?.name}>
                      {user?.name ?? "Guest"}
                    </p>
                    <p className="font-mono text-[9px] uppercase tracking-wider text-muted-foreground">
                      {roleLabel(user?.role)}
                    </p>
                  </div>
                </div>

                <button
                  onClick={handleLogout}
                  aria-label="Sign out"
                  className="grid h-8 w-8 place-items-center rounded-lg border border-border bg-surface text-muted-foreground hover:bg-accent hover:text-destructive transition-colors"
                >
                  <LogOut className="h-4 w-4" />
                </button>
              </div>

              <div className="flex items-center gap-2 pt-1">
                <button
                  onClick={toggleTheme}
                  className="flex-1 flex items-center justify-center gap-2 h-9 rounded-xl border border-border bg-surface text-xs font-medium text-muted-foreground hover:text-foreground transition-colors"
                >
                  {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
                  <span>{theme === "dark" ? "Light" : "Dark"}</span>
                </button>
                <button className="flex-1 flex items-center justify-center gap-2 h-9 rounded-xl border border-border bg-surface text-xs font-medium text-muted-foreground hover:text-foreground transition-colors">
                  <Bell className="h-3.5 w-3.5" />
                  <span>Alerts</span>
                </button>
              </div>
            </div>
          </SheetContent>
        </Sheet>
      </div>

      {/* Desktop & Tablet Header Bar (>= md) */}
      <div className="hidden w-full items-center justify-between md:flex md:gap-3">
        <div className="relative flex-1 max-w-xl">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <input
            type="search"
            placeholder="Search documents, chats, settings…"
            className="h-10 w-full rounded-xl border border-border bg-surface pl-10 pr-16 text-sm text-foreground placeholder:text-muted-foreground focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20"
          />
          <kbd className="pointer-events-none absolute right-2.5 top-1/2 hidden -translate-y-1/2 rounded-md border border-border bg-background px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground sm:inline-block">
            ⌘ K
          </kbd>
        </div>

        <div className="ml-auto flex items-center gap-1.5">
          <button
            onClick={toggleTheme}
            aria-label="Toggle theme"
            title="Toggle theme"
            className="grid h-10 w-10 place-items-center rounded-xl border border-border bg-surface text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
          <button
            aria-label="Notifications"
            title="Notifications"
            className="relative grid h-10 w-10 place-items-center rounded-xl border border-border bg-surface text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
          >
            <Bell className="h-4 w-4" />
            <span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-brand" />
          </button>
          <div className="ml-2 flex items-center gap-2.5 rounded-xl border border-border bg-surface py-1.5 pl-1.5 pr-3 max-w-[200px]">
            <Avatar className="h-7 w-7 shrink-0">
              <AvatarFallback className="bg-brand text-brand-foreground text-xs font-semibold">
                {initials(user?.name ?? "?")}
              </AvatarFallback>
            </Avatar>
            <div className="hidden text-left sm:block min-w-0">
              <p className="truncate text-xs font-medium leading-tight text-foreground" title={user?.name}>
                {user?.name ?? "Guest"}
              </p>
              <p className="font-mono text-[10px] text-muted-foreground">{roleLabel(user?.role)}</p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            aria-label="Sign out"
            title="Sign out"
            className="grid h-10 w-10 place-items-center rounded-xl border border-border bg-surface text-muted-foreground transition-colors hover:bg-accent hover:text-destructive"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </header>
  );
}
