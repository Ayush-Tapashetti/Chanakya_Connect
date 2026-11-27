import { Send } from "lucide-react";
import { useState } from "react";
import type { FormEvent } from "react";

import { invalidate, useMutation } from "../hooks/useApi";
import { createPost } from "../lib/api";
import { mapServerError } from "../lib/forms";
import { Button } from "./ui/Button";
import { TextArea } from "./ui/Field";

const MAX = 1000;

export function PostComposer() {
  const [body, setBody] = useState("");
  const [error, setError] = useState<string | undefined>();
  const create = useMutation((text: string) => createPost(text));
  const length = body.trim().length;

  async function onSubmit(e: FormEvent): Promise<void> {
    e.preventDefault();
    if (length < 1) return setError("Write something to share first.");
    if (length > MAX) return setError(`Posts can be up to ${MAX} characters.`);
    setError(undefined);
    const res = await create.mutate(body);
    if (res.ok) {
      setBody("");
      invalidate("posts"); // refresh "My posts"
    } else {
      const { fields, general } = mapServerError(res.error);
      setError(fields["body"] ?? general ?? "Could not post.");
    }
  }

  return (
    <form onSubmit={(e) => void onSubmit(e)} className="space-y-2 rounded-card border border-line bg-surface p-4" noValidate>
      <TextArea label="Share a project or idea" rows={3} value={body} error={error}
                placeholder="What are you building or thinking about?"
                onChange={(e) => setBody(e.target.value)} />
      <div className="flex items-center justify-between">
        <span className={`text-sm ${length > MAX ? "text-danger" : "text-muted"}`} aria-live="polite">{length} / {MAX}</span>
        <Button type="submit" pending={create.isPending} icon={<Send className="size-4" aria-hidden />}>Post</Button>
      </div>
    </form>
  );
}
