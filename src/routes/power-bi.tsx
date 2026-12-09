import { createFileRoute } from "@tanstack/react-router";
import { BarChart3 } from "lucide-react";
import { useI18n } from "@/i18n/I18nProvider";
import { ComingSoon } from "@/components/workspace/ComingSoon";

export const Route = createFileRoute("/power-bi")({
  head: () => ({
    meta: [
      { title: "Power BI — The Analyst AI" },
      { name: "description", content: "Power BI in The Analyst AI, the AI data analysis workspace." },
      { property: "og:title", content: "Power BI — The Analyst AI" },
      { property: "og:description", content: "Power BI in The Analyst AI, the AI data analysis workspace." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Page,
});

function Page() {
  const { t } = useI18n();
  return <ComingSoon title={t.nav.powerBi} icon={BarChart3} />;
}
