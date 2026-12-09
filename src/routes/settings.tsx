import { createFileRoute } from "@tanstack/react-router";
import { Settings } from "lucide-react";
import { useI18n } from "@/i18n/I18nProvider";
import { ComingSoon } from "@/components/workspace/ComingSoon";

export const Route = createFileRoute("/settings")({
  head: () => ({
    meta: [
      { title: "Settings — The Analyst AI" },
      { name: "description", content: "Settings in The Analyst AI, the AI data analysis workspace." },
      { property: "og:title", content: "Settings — The Analyst AI" },
      { property: "og:description", content: "Settings in The Analyst AI, the AI data analysis workspace." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Page,
});

function Page() {
  const { t } = useI18n();
  return <ComingSoon title={t.nav.settings} icon={Settings} />;
}
