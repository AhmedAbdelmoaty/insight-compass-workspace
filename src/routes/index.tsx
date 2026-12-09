import { useState } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useI18n } from "@/i18n/I18nProvider";
import { PageHeader } from "@/components/workspace/PageHeader";
import { FileDropzone } from "@/components/workspace/FileDropzone";
import { ChatComposer } from "@/components/workspace/ChatComposer";
import { api } from "@/lib/api/endpoints";
import { datasetErrorMessage } from "@/lib/api/errors";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Workspace — The Analyst AI" },
      {
        name: "description",
        content: "Your AI-powered workspace for Excel, Power BI and business data analysis.",
      },
      { property: "og:title", content: "Workspace — The Analyst AI" },
      {
        property: "og:description",
        content: "Your AI-powered workspace for Excel, Power BI and business data analysis.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Workspace,
});

function Workspace() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState<number | null>(null);
  const [error, setError] = useState<unknown | null>(null);

  const upload = async (file: File | null) => {
    if (!file) return;
    setUploading(true);
    setProgress(null);
    setError(null);
    try {
      const profile = await api.uploadDataset(file, setProgress);
      window.sessionStorage.setItem("analyst-ai-active-dataset", profile.id);
      await navigate({ to: "/datasets" });
    } catch (cause) {
      setError(cause);
    } finally {
      setUploading(false);
    }
  };
  return (
    <div className="mx-auto w-full max-w-5xl space-y-8 px-4 py-8 sm:px-8 sm:py-12">
      <PageHeader
        eyebrow={t.workspace.eyebrow}
        title={t.workspace.title}
        subtitle={t.workspace.subtitle}
      />
      <div className="grid gap-6 lg:grid-cols-2">
        <FileDropzone onFileSelected={upload} busy={uploading} progress={progress} />
        <ChatComposer />
      </div>
      {error != null && (
        <p
          role="alert"
          className="rounded-lg border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive"
        >
          {datasetErrorMessage(error, t)}
        </p>
      )}
    </div>
  );
}
