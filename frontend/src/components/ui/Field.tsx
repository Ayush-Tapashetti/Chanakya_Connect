import { useId } from "react";
import type { InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";

import { cn } from "../../lib/cn";

const CONTROL =
  "w-full rounded-control border bg-surface px-3 py-2 text-ink placeholder:text-muted/70 disabled:opacity-60";

interface ShellProps {
  label: string;
  error?: string | undefined;
  hint?: string;
  children: (ids: { id: string; describedBy: string | undefined; invalid: boolean }) => ReactNode;
}

/** Label + control + error text, wired together for screen readers. */
function FieldShell({ label, error, hint, children }: ShellProps) {
  const id = useId();
  const messageId = `${id}-msg`;
  const hasMessage = Boolean(error ?? hint);
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium">{label}</label>
      {children({ id, describedBy: hasMessage ? messageId : undefined, invalid: Boolean(error) })}
      {hasMessage && (
        <p id={messageId} className={cn("text-sm", error ? "text-danger" : "text-muted")}>{error ?? hint}</p>
      )}
    </div>
  );
}

type Extra = { label: string; error?: string | undefined; hint?: string };

export function TextField({ label, error, hint, className, ...rest }: Extra & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <FieldShell label={label} error={error} {...(hint ? { hint } : {})}>
      {({ id, describedBy, invalid }) => (
        <input id={id} aria-invalid={invalid || undefined} aria-describedby={describedBy}
               className={cn(CONTROL, invalid ? "border-danger" : "border-line", className)} {...rest} />
      )}
    </FieldShell>
  );
}

export function TextArea({ label, error, hint, className, ...rest }: Extra & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <FieldShell label={label} error={error} {...(hint ? { hint } : {})}>
      {({ id, describedBy, invalid }) => (
        <textarea id={id} aria-invalid={invalid || undefined} aria-describedby={describedBy}
                  className={cn(CONTROL, "resize-y", invalid ? "border-danger" : "border-line", className)} {...rest} />
      )}
    </FieldShell>
  );
}

export function SelectField({ label, error, hint, className, children, ...rest }: Extra & SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <FieldShell label={label} error={error} {...(hint ? { hint } : {})}>
      {({ id, describedBy, invalid }) => (
        <select id={id} aria-invalid={invalid || undefined} aria-describedby={describedBy}
                className={cn(CONTROL, invalid ? "border-danger" : "border-line", className)} {...rest}>
          {children}
        </select>
      )}
    </FieldShell>
  );
}
