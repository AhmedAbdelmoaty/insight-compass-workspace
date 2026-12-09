import { createFileRoute } from "@tanstack/react-router";
import { Lightbulb } from "lucide-react";
import { useI18n } from "@/i18n/I18nProvider";
import { ComingSoon } from "@/components/workspace/ComingSoon";

export const Route = createFileRoute("/insights")({
  head: () => ({
    meta: [
      { title: "Insights — The Analyst AI" },
      { name: "description", content: "Insights in The Analyst AI, the AI data analysis workspace." },
      { property: "og:title", content: "Insights — The Analyst AI" },
      { property: "og:description", content: "Insights in The Analyst AI, the AI data analysis workspace." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Page,
});

function Page() {
  const { t } = useI18n();
  return <ComingSoon title={t.nav.insights} icon={Lightbulb} />;
}
