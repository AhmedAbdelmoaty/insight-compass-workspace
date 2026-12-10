import { useId, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { ArrowUp, Paperclip, Sparkles } from "lucide-react";
import { useI18n } from "@/i18n/I18nProvider";

export function ChatComposer({
  onSubmit,
  onFileSelected,
  busy = false,
}: {
  onSubmit?: (message: string) => void;
  onFileSelected?: (file: File) => void;
  busy?: boolean;
}) {
  const { t } = useI18n();
  const id = useId();
  const [value, setValue] = useState("");
  const fileInput = useRef<HTMLInputElement>(null);

  const submit = (e?: FormEvent) => {
    e?.preventDefault();
    const msg = value.trim();
    if (!msg || !onSubmit || busy) return;
    onSubmit?.(msg);
    setValue("");
  };
  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <form
      onSubmit={submit}
      className="rounded-2xl border border-border bg-card p-3 shadow-soft sm:p-4"
    >
      <label htmlFor={id} className="mb-3 flex items-center gap-2 text-base font-semibold">
        <Sparkles className="size-4 text-primary" aria-hidden />
        {t.chat.label}
      </label>
      <div className="flex items-end gap-2 rounded-xl border border-input bg-background p-2 focus-within:border-primary/50 focus-within:ring-2 focus-within:ring-primary/15">
        <input
          ref={fileInput}
          type="file"
          accept=".csv,.xlsx"
          className="sr-only"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) onFileSelected?.(file);
            event.target.value = "";
          }}
        />
        <button
          type="button"
          disabled={busy || !onFileSelected}
          onClick={() => fileInput.current?.click()}
          aria-label={t.chat.attach}
          className="grid size-9 shrink-0 place-items-center rounded-lg text-muted-foreground hover:bg-muted disabled:opacity-40"
        >
          <Paperclip className="size-4" aria-hidden />
        </button>
        <textarea
          id={id}
          rows={2}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder={t.chat.placeholder}
          className="max-h-40 min-h-12 flex-1 resize-none bg-transparent px-2 py-1.5 text-sm outline-hidden placeholder:text-muted-foreground"
        />
        <button
          type="submit"
          disabled={!onSubmit || !value.trim() || busy}
          aria-label={t.chat.send}
          className="grid size-9 shrink-0 place-items-center rounded-lg bg-primary text-primary-foreground transition hover:bg-primary/90 disabled:opacity-40"
        >
          <ArrowUp className="size-4" aria-hidden />
        </button>
      </div>
      <p className="mt-2 text-xs text-muted-foreground">{t.chat.note}</p>
    </form>
  );
}
