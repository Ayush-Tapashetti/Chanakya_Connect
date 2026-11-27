import type { ReactNode } from "react";

import { cn } from "../../lib/cn";

const TONES = {
  neutral: "bg-slate-soft text-ink",
  primary: "bg-primary-soft text-primary",
  amber: "bg-amber-soft text-amber",
  teal: "bg-teal-soft text-teal",
} as const;

export function Badge({ tone = "neutral", children }: { tone?: keyof typeof TONES; children: ReactNode }) {
  return <span className={cn("inline-block rounded-tag px-2 py-0.5 text-xs font-medium", TONES[tone])}>{children}</span>;
}
