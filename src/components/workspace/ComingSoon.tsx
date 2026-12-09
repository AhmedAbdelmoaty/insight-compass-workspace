import type { LucideIcon } from "lucide-react";
import { useI18n } from "@/i18n/I18nProvider";
import { PageHeader } from "./PageHeader";

export function ComingSoon({ title, icon: Icon }: { title: string; icon: LucideIcon }) {
  const { t } = useI18n();
  return (
    <div className="mx-auto w-full max-w-5xl space-y-8 px-4 py-8 sm:px-8 sm:py-12">
      <PageHeader title={title} />
      <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-border bg-card px-6 py-20 text-center">
        <span className="mb-4 grid size-12 place-items-center rounded-xl bg-primary/10 text-primary"><Icon className="size-6" aria-hidden /></span>
        <p className="max-w-sm text-sm text-muted-foreground">{t.comingSoon}</p>
      </div>
    </div>
  );
}
