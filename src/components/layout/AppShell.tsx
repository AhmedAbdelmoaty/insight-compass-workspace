import { useState, type ReactNode } from "react";
import { Languages, Menu } from "lucide-react";
import { Link, useRouterState } from "@tanstack/react-router";
import { useI18n } from "@/i18n/I18nProvider";
import { AppSidebar } from "./AppSidebar";
import { BrandMark } from "./BrandMark";

export function AppShell({ children }: { children: ReactNode }) {
  const { t, toggleLocale, locale } = useI18n();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const isConversation = useRouterState({ select: (state) => state.location.pathname === "/" });

  return (
    <div className="flex min-h-screen w-full bg-background">
      {!isConversation && (
        <AppSidebar
          collapsed={collapsed}
          onToggleCollapsed={() => setCollapsed((c) => !c)}
          mobileOpen={mobileOpen}
          onCloseMobile={() => setMobileOpen(false)}
        />
      )}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-border bg-background/85 px-4 backdrop-blur sm:px-6">
          {!isConversation && (
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-md p-2 text-muted-foreground hover:bg-muted lg:hidden"
              aria-label={t.sidebar.open}
            >
              <Menu className="size-5" />
            </button>
          )}
          <div className={`flex items-center gap-2 ${isConversation ? "" : "lg:hidden"}`}>
            <BrandMark className="size-7" />
            <span className="text-sm font-semibold" dir="ltr">
              {t.brand}
            </span>
          </div>
          {isConversation && (
            <Link
              to="/settings"
              className="ms-auto text-xs text-muted-foreground hover:text-foreground"
            >
              {t.nav.settings}
            </Link>
          )}
          <button
            onClick={toggleLocale}
            className={`${isConversation ? "" : "ms-auto "}inline-flex h-9 items-center gap-2 rounded-lg border border-border bg-card px-3 text-sm font-medium text-foreground hover:bg-muted`}
            lang={locale === "ar" ? "en" : "ar"}
            aria-label={`${t.language.label}: ${t.language.switchTo}`}
          >
            <Languages className="size-4 text-muted-foreground" aria-hidden />
            {t.language.switchTo}
          </button>
        </header>
        <main className="flex-1">{children}</main>
      </div>
    </div>
  );
}
