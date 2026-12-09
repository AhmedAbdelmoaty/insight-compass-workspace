import { useId, useState, type FormEvent, type KeyboardEvent } from "react";
import { ArrowUp, Sparkles } from "lucide-react";
import { useI18n } from "@/i18n/I18nProvider";

/** AI messaging remains unavailable until a provider and safe tools are connected. */
export function ChatComposer({ onSubmit }: { onSubmit?: (message: string) => void }) {
  const { t } = useI18n();
  const id = useId();
  const [value, setValue] = useState("");

  const submit = (e?: FormEvent) => {
    e?.preventDefault();
    const msg = value.trim();
    if (!msg || !onSubmit) return;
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
      className="rounded-2xl border border-border bg-card p-5 shadow-soft sm:p-6"
    >
      <label htmlFor={id} className="mb-3 flex items-center gap-2 text-base font-semibold">
        <Sparkles className="size-4 text-primary" aria-hidden />
        {t.chat.label}
      </label>
      <div className="flex items-end gap-2 rounded-xl border border-input bg-background p-2 focus-within:border-primary/50 focus-within:ring-2 focus-within:ring-primary/15">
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
          disabled={!onSubmit || !value.trim()}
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
