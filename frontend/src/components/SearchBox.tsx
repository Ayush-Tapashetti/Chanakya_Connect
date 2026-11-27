import { Search } from "lucide-react";
import { useId, useState } from "react";
import type { FormEvent, KeyboardEvent } from "react";
import { useNavigate } from "react-router-dom";

import { useDebounced } from "../hooks/useDebounced";
import { useQuery } from "../hooks/useApi";
import { search } from "../lib/api";
import { Avatar } from "./ui/Avatar";

/** Header search: suggestions appear as you type (prefix search on the server's trie). */
export function SearchBox() {
  const navigate = useNavigate();
  const listId = useId();
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const query = useDebounced(text.trim(), 200);

  const results = useQuery(`search:box:${query}`, (signal) => search(query, 6, signal), {
    enabled: query.length > 0,
  });
  const hits = query === text.trim() ? (results.data ?? []) : []; // hide stale results while typing

  function go(path: string): void {
    setOpen(false);
    setText("");
    setActive(-1);
    navigate(path);
  }

  function onKeyDown(e: KeyboardEvent<HTMLInputElement>): void {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setOpen(true);
      setActive((i) => Math.min(i + 1, hits.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((i) => Math.max(i - 1, -1));
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  }

  function onSubmit(e: FormEvent): void {
    e.preventDefault();
    const picked = hits[active];
    if (picked) go(`/u/${picked.user.user_id}`);
    else if (text.trim()) go(`/search?q=${encodeURIComponent(text.trim())}`);
  }

  const expanded = open && text.trim().length > 0;
  return (
    <form role="search" onSubmit={onSubmit} className="relative"
          onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false); }}>
      <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" aria-hidden />
      <input
        type="search" value={text} placeholder="Search students by name or username"
        aria-label="Search students" role="combobox" aria-expanded={expanded} aria-controls={listId}
        aria-autocomplete="list" aria-activedescendant={active >= 0 ? `${listId}-${active}` : undefined}
        onChange={(e) => { setText(e.target.value); setOpen(true); setActive(-1); }}
        onFocus={() => setOpen(true)} onKeyDown={onKeyDown}
        className="w-full rounded-control border border-line bg-paper py-2 pl-9 pr-3 text-sm placeholder:text-muted"
      />
      {expanded && (
        <ul id={listId} role="listbox" aria-label="Suggestions"
            className="absolute left-0 right-0 top-full z-30 mt-1 overflow-hidden rounded-card border border-line bg-surface shadow-lg">
          {hits.map((h, i) => (
            <li key={h.user.user_id} id={`${listId}-${i}`} role="option" aria-selected={i === active}
                onMouseDown={(e) => e.preventDefault()} onClick={() => go(`/u/${h.user.user_id}`)}
                className={`flex items-center gap-2.5 px-3 py-2 ${i === active ? "bg-primary-soft" : "hover:bg-slate-soft"}`}>
              <Avatar name={h.user.name} userId={h.user.user_id} size="sm" />
              <span className="min-w-0">
                <span className="block truncate text-sm font-medium">{h.user.name}</span>
                <span className="block truncate text-xs text-muted">@{h.user.username} · {h.user.programme}</span>
              </span>
            </li>
          ))}
          {hits.length === 0 && (
            <li className="px-3 py-2.5 text-sm text-muted" role="presentation">
              {results.status === "error" ? "Search is unavailable right now." : query === text.trim() && results.status === "success" ? "No students match that." : "Searching…"}
            </li>
          )}
          {hits.length > 0 && (
            <li role="presentation" className="border-t border-line px-3 py-1.5 text-xs text-muted">
              Press Enter to see all results
            </li>
          )}
        </ul>
      )}
    </form>
  );
}
