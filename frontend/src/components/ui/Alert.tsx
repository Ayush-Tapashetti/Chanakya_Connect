import { CircleAlert, Info, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";

import { cn } from "../../lib/cn";

type Tone = "info" | "warning" | "danger";

const TONES: Record<Tone, { box: string; icon: typeof Info }> = {
  info: { box: "bg-primary-soft text-ink border-primary/20", icon: Info },
  warning: { box: "bg-amber-soft text-amber border-amber/30", icon: TriangleAlert },
  danger: { box: "bg-danger-soft text-danger border-danger/30", icon: CircleAlert },
};

/** `role="alert"` interrupts screen readers (use for failures); `status` is polite. */
export function Alert({ tone = "info", live = "status", children, action }: {
  tone?: Tone; live?: "status" | "alert"; children: ReactNode; action?: ReactNode;
}) {
  const { box, icon: Icon } = TONES[tone];
  return (
    <div role={live} className={cn("flex items-start gap-2.5 rounded-control border px-3.5 py-2.5 text-sm", box)}>
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden />
      <div className="flex-1">{children}</div>
      {action}
    </div>
  );
}
