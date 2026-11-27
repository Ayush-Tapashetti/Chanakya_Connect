import { cn } from "../../lib/cn";
import { initials } from "../../lib/format";

// A fixed set of tone pairs; the user id picks one so a person keeps the same colour everywhere.
const TONES = [
  "bg-primary-soft text-primary",
  "bg-amber-soft text-amber",
  "bg-teal-soft text-teal",
  "bg-violet-soft text-violet",
  "bg-danger-soft text-danger",
  "bg-slate-soft text-ink",
];

export function Avatar({ name, userId, size = "md" }: { name: string; userId: number; size?: "sm" | "md" | "lg" }) {
  const dims = { sm: "size-8 text-xs", md: "size-10 text-sm", lg: "size-20 text-2xl" }[size];
  return (
    <span aria-hidden
      className={cn("inline-flex shrink-0 items-center justify-center rounded-full font-display font-semibold",
                    dims, TONES[userId % TONES.length])}>
      {initials(name)}
    </span>
  );
}
