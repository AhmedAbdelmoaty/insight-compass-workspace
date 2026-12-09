import { useId, useRef, useState, type DragEvent } from "react";
import { FileSpreadsheet, UploadCloud, X } from "lucide-react";
import { useI18n } from "@/i18n/I18nProvider";
import { cn } from "@/lib/utils";

const ACCEPTED = [".xlsx", ".csv"];
const isAccepted = (f: File) => ACCEPTED.some((ext) => f.name.toLowerCase().endsWith(ext));
const formatSize = (b: number) =>
  b < 1024 * 1024 ? `${(b / 1024).toFixed(1)} KB` : `${(b / 1024 / 1024).toFixed(1)} MB`;

export function FileDropzone({
  onFileSelected,
  busy = false,
  progress,
}: {
  onFileSelected?: (file: File | null) => void;
  busy?: boolean;
  progress?: number | null;
}) {
  const { t } = useI18n();
  const inputId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState(false);

  const pick = (f: File | undefined) => {
    if (!f) return;
    if (!isAccepted(f) || f.size > 10 * 1024 * 1024) {
      setError(true);
      return;
    }
    setError(false);
    setFile(f);
    onFileSelected?.(f);
  };
  const clear = () => {
    setFile(null);
    onFileSelected?.(null);
    if (inputRef.current) inputRef.current.value = "";
  };
  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
    pick(e.dataTransfer.files[0]);
  };

  return (
    <section
      aria-labelledby={`${inputId}-title`}
      className="rounded-2xl border border-border bg-card p-5 shadow-soft sm:p-6"
    >
      <h2 id={`${inputId}-title`} className="mb-4 text-base font-semibold">
        {t.upload.title}
      </h2>
      {file ? (
        <div className="flex items-center gap-3 rounded-xl border border-border bg-muted/50 p-4">
          <span className="grid size-10 shrink-0 place-items-center rounded-lg bg-primary/10 text-primary">
            <FileSpreadsheet className="size-5" aria-hidden />
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium" dir="ltr">
              {file.name}
            </p>
            <p className="text-xs text-muted-foreground">
              {t.upload.selected} · <span dir="ltr">{formatSize(file.size)}</span>
            </p>
          </div>
          <button
            onClick={clear}
            disabled={busy}
            className="rounded-md p-2 text-muted-foreground hover:bg-muted hover:text-foreground disabled:opacity-40"
            aria-label={t.upload.remove}
          >
            <X className="size-4" />
          </button>
        </div>
      ) : (
        <label
          htmlFor={inputId}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={cn(
            "flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition-colors focus-within:ring-2 focus-within:ring-ring",
            dragging
              ? "border-primary bg-primary/5"
              : "border-border bg-muted/40 hover:border-primary/40 hover:bg-muted/70",
          )}
        >
          <span className="mb-3 grid size-12 place-items-center rounded-full bg-card text-primary shadow-soft">
            <UploadCloud className="size-6" aria-hidden />
          </span>
          <p className="text-sm text-foreground">
            {t.upload.hint}{" "}
            <span className="font-semibold text-primary underline-offset-4 hover:underline">
              {t.upload.browse}
            </span>
          </p>
          <p className="mt-1 text-xs text-muted-foreground">{t.upload.formats}</p>
          <input
            ref={inputRef}
            id={inputId}
            type="file"
            accept={ACCEPTED.join(",")}
            disabled={busy}
            className="sr-only"
            onChange={(e) => pick(e.target.files?.[0])}
          />
        </label>
      )}
      {error && (
        <p role="alert" className="mt-3 text-sm text-destructive">
          {t.upload.invalid}
        </p>
      )}
      {busy && (
        <p role="status" className="mt-3 text-sm text-muted-foreground">
          {t.upload.uploading} {progress != null ? `${progress}%` : ""}
        </p>
      )}
    </section>
  );
}
