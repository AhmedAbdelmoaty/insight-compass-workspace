import { Link, useRouterState } from "@tanstack/react-router";
import { PanelLeftClose, PanelLeftOpen, X } from "lucide-react";
import { primaryNav, secondaryNav, type NavItem } from "@/config/navigation";
import { useI18n } from "@/i18n/I18nProvider";
import { cn } from "@/lib/utils";
import { BrandMark } from "./BrandMark";

type Props = { collapsed: boolean; onToggleCollapsed: () => void; mobileOpen: boolean; onCloseMobile: () => void };

export function AppSidebar({ collapsed, onToggleCollapsed, mobileOpen, onCloseMobile }: Props) {
  const { t, dir } = useI18n();
  const pathname = useRouterState({ select: (s) => s.location.pathname });

  const renderItem = (item: NavItem) => {
    const active = item.to === "/" ? pathname === "/" : pathname.startsWith(item.to);
    const label = t.nav[item.key];
    return (
      <li key={item.key}>
        <Link
          to={item.to}
          onClick={onCloseMobile}
          aria-current={active ? "page" : undefined}
          title={collapsed ? label : undefined}
          className={cn(
            "group flex h-10 items-center gap-3 rounded-lg px-3 text-sm font-medium transition-colors focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring",
            active ? "bg-primary/10 text-primary" : "text-sidebar-foreground/75 hover:bg-sidebar-accent hover:text-sidebar-foreground",
            collapsed && "lg:justify-center lg:px-0",
          )}
        >
          <item.icon className="size-[18px] shrink-0" aria-hidden />
          <span className={cn("truncate", collapsed && "lg:sr-only")}>{label}</span>
        </Link>
      </li>
    );
  };

  const CollapseIcon = (dir === "rtl") !== collapsed ? PanelLeftOpen : PanelLeftClose;

  return (
    <>
      <div
        className={cn("fixed inset-0 z-40 bg-foreground/30 backdrop-blur-sm transition-opacity lg:hidden", mobileOpen ? "opacity-100" : "pointer-events-none opacity-0")}
        onClick={onCloseMobile}
        aria-hidden
      />
      <aside
        className={cn(
          "fixed inset-y-0 start-0 z-50 flex w-64 flex-col border-e border-sidebar-border bg-sidebar transition-[transform,width] duration-200 lg:sticky lg:top-0 lg:h-screen",
          !mobileOpen && "max-lg:-translate-x-full max-lg:rtl:translate-x-full",
          collapsed ? "lg:w-[72px]" : "lg:w-64",
        )}
      >
        <div className={cn("flex h-16 items-center gap-2 px-4", collapsed && "lg:justify-center lg:px-0")}>
          <BrandMark className="size-8 shrink-0" />
          <span className={cn("truncate text-[15px] font-semibold tracking-tight", collapsed && "lg:hidden")} dir="ltr">
            {t.brand}
          </span>
          <button onClick={onCloseMobile} className="ms-auto rounded-md p-2 text-muted-foreground hover:bg-sidebar-accent lg:hidden" aria-label={t.sidebar.close}>
            <X className="size-4" />
          </button>
        </div>

        <nav aria-label={t.sidebar.main} className="flex flex-1 flex-col overflow-y-auto px-3 py-2">
          <ul className="space-y-1">{primaryNav.map(renderItem)}</ul>
          <ul className="mt-auto space-y-1 border-t border-sidebar-border pt-3">{secondaryNav.map(renderItem)}</ul>
        </nav>

        <div className="hidden border-t border-sidebar-border p-3 lg:block">
          <button
            onClick={onToggleCollapsed}
            aria-label={collapsed ? t.sidebar.expand : t.sidebar.collapse}
            aria-expanded={!collapsed}
            className={cn("flex h-9 w-full items-center gap-3 rounded-lg px-3 text-sm text-muted-foreground hover:bg-sidebar-accent hover:text-foreground", collapsed && "justify-center px-0")}
          >
            <CollapseIcon className="size-[18px] shrink-0" aria-hidden />
            {!collapsed && <span>{t.sidebar.collapse}</span>}
          </button>
        </div>
      </aside>
    </>
  );
}
