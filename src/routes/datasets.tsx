import { createFileRoute } from "@tanstack/react-router";
import { DatasetWorkbench } from "@/components/workspace/DatasetWorkbench";

export const Route = createFileRoute("/datasets")({
  head: () => ({
    meta: [
      { title: "Datasets — The Analyst AI" },
      {
        name: "description",
        content: "Datasets in The Analyst AI, the AI data analysis workspace.",
      },
      { property: "og:title", content: "Datasets — The Analyst AI" },
      {
        property: "og:description",
        content: "Datasets in The Analyst AI, the AI data analysis workspace.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Page,
});

function Page() {
  return <DatasetWorkbench />;
}
