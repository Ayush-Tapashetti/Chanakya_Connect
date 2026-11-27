import { useState } from "react";
import type { ReactNode } from "react";

import { Button } from "./ui/Button";

/** Two-step destructive action: the first click asks, the second confirms. */
export function ConfirmButton({ label, question, onConfirm, pending, icon }: {
  label: string; question: string; onConfirm: () => void; pending?: boolean; icon?: ReactNode;
}) {
  const [asking, setAsking] = useState(false);
  if (!asking) {
    return <Button size="sm" variant="ghost" icon={icon} onClick={() => setAsking(true)}>{label}</Button>;
  }
  return (
    <span role="group" aria-label={question} className="inline-flex items-center gap-1.5 text-sm">
      <span className="text-muted">{question}</span>
      <Button size="sm" variant="danger" pending={pending ?? false} onClick={() => { onConfirm(); setAsking(false); }}>Yes</Button>
      <Button size="sm" variant="secondary" onClick={() => setAsking(false)}>No</Button>
    </span>
  );
}
