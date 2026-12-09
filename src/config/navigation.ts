import { BarChart3, Database, FileSpreadsheet, LayoutDashboard, Lightbulb, LayoutGrid, Settings, Sparkles, type LucideIcon } from "lucide-react";
import type { Dictionary } from "@/i18n/translations";

export type NavKey = keyof Dictionary["nav"];
export type NavItem = { key: NavKey; to: "/" | "/datasets" | "/ai-analyst" | "/insights" | "/dashboards" | "/excel" | "/power-bi" | "/settings"; icon: LucideIcon };

/** Single source of truth for sidebar navigation. Add a route file and an entry here to extend. */
export const primaryNav: NavItem[] = [
  { key: "workspace", to: "/", icon: LayoutGrid },
  { key: "datasets", to: "/datasets", icon: Database },
  { key: "aiAnalyst", to: "/ai-analyst", icon: Sparkles },
  { key: "insights", to: "/insights", icon: Lightbulb },
  { key: "dashboards", to: "/dashboards", icon: LayoutDashboard },
  { key: "excel", to: "/excel", icon: FileSpreadsheet },
  { key: "powerBi", to: "/power-bi", icon: BarChart3 },
];

export const secondaryNav: NavItem[] = [{ key: "settings", to: "/settings", icon: Settings }];
