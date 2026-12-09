import { createFileRoute } from "@tanstack/react-router";
import { useI18n } from "@/i18n/I18nProvider";
import { PageHeader } from "@/components/workspace/PageHeader";
import { FileDropzone } from "@/components/workspace/FileDropzone";
import { ChatComposer } from "@/components/workspace/ChatComposer";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Workspace — The Analyst AI" },
      { name: "description", content: "Your AI-powered workspace for Excel, Power BI and business data analysis." },
      { property: "og:title", content: "Workspace — The Analyst AI" },
      { property: "og:description", content: "Your AI-powered workspace for Excel, Power BI and business data analysis." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Workspace,
});

function Workspace() {
  const { t } = useI18n();
  return (
    <div className="mx-auto w-full max-w-5xl space-y-8 px-4 py-8 sm:px-8 sm:py-12">
      <PageHeader eyebrow={t.workspace.eyebrow} title={t.workspace.title} subtitle={t.workspace.subtitle} />
      <div className="grid gap-6 lg:grid-cols-2">
        <FileDropzone />
        <ChatComposer />
      </div>
    </div>
  );
}
