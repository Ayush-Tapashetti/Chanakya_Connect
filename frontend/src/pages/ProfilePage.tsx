import { Pencil } from "lucide-react";
import { useState } from "react";
import type { FormEvent } from "react";
import { useParams } from "react-router-dom";

import { ChainView } from "../components/ChainView";
import { ProfileFields } from "../components/ProfileFields";
import { RelationActions } from "../components/RelationActions";
import { ErrorState, QueryView } from "../components/state";
import { UserRow } from "../components/UserRow";
import { Alert } from "../components/ui/Alert";
import { Avatar } from "../components/ui/Avatar";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { useAuth, useCurrentUser } from "../hooks/useAuth";
import { invalidate, useMutation, useQuery } from "../hooks/useApi";
import * as api from "../lib/api";
import { mapServerError, validateProfileValues } from "../lib/forms";
import type { FieldErrors, ProfileValues } from "../lib/forms";
import { parseSkills } from "../lib/format";
import type { User } from "../types/api";

function EditProfile({ user, onDone }: { user: User; onDone: () => void }) {
  const { setUser } = useAuth();
  const [values, setValues] = useState<ProfileValues>({
    name: user.name, programme: user.programme, year: String(user.year), bio: user.bio, skills: user.skills.join(", "),
  });
  const [errors, setErrors] = useState<FieldErrors>({});
  const [general, setGeneral] = useState<string | null>(null);
  const save = useMutation(() => api.updateProfile({
    name: values.name, programme: values.programme, year: Number(values.year),
    bio: values.bio, skills: parseSkills(values.skills),
  }));

  async function onSubmit(e: FormEvent): Promise<void> {
    e.preventDefault();
    const found = validateProfileValues(values, parseSkills(values.skills));
    setErrors(found);
    setGeneral(null);
    if (Object.keys(found).length > 0) return;
    const res = await save.mutate(undefined);
    if (res.ok) {
      setUser(res.data); // header avatar updates immediately
      invalidate("profile", "search", "connections", "requests", "suggestions", "feed", "posts", "path", "mutual");
      onDone();
    } else {
      const mapped = mapServerError(res.error);
      setErrors(mapped.fields);
      setGeneral(mapped.general);
    }
  }

  return (
    <form onSubmit={(e) => void onSubmit(e)} noValidate className="space-y-4 rounded-card border border-line bg-surface p-5">
      <h2 className="text-lg font-semibold">Edit your profile</h2>
      {general && <Alert tone="danger" live="alert">{general}</Alert>}
      <ProfileFields values={values} errors={errors} onChange={setValues} />
      <div className="flex gap-2">
        <Button type="submit" pending={save.isPending}>Save changes</Button>
        <Button variant="secondary" onClick={onDone}>Cancel</Button>
      </div>
    </form>
  );
}

function Connection({ userId }: { userId: number }) {
  const path = useQuery(`path:${userId}`, (s) => api.getPath(userId, s), { refetchInterval: 30_000 });
  const mutual = useQuery(`mutual:${userId}`, (s) => api.listMutual(userId, s));
  return (
    <>
      <section aria-labelledby="chain-title" className="rounded-card border border-line bg-surface p-5">
        <h2 id="chain-title" className="sr-only">How you are connected</h2>
        <QueryView query={path} label="Tracing the shortest chain">{(p) => <ChainView path={p} />}</QueryView>
      </section>
      <section aria-labelledby="mutual-title" className="space-y-2">
        <h2 id="mutual-title" className="text-lg font-semibold">Mutual connections</h2>
        <QueryView query={mutual}>
          {(list) => list.length === 0
            ? <p className="text-muted">You have no connections in common yet.</p>
            : <ul className="space-y-2">{list.map((u) => <UserRow key={u.user_id} user={u} />)}</ul>}
        </QueryView>
      </section>
    </>
  );
}

export default function ProfilePage() {
  const me = useCurrentUser();
  const userId = Number(useParams().id);
  const [editing, setEditing] = useState(false);
  const valid = Number.isInteger(userId) && userId > 0;
  const profile = useQuery(`profile:${userId}`, (s) => api.getProfile(userId, s), { enabled: valid, refetchInterval: 30_000 });

  if (!valid) return <ErrorState error={new Error("That profile address is not valid.")} />;
  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <QueryView query={profile} label="Loading profile">
        {({ user, relation, connection_count }) => {
          const isMe = user.user_id === me.user_id;
          return (
            <>
              <section className="rounded-card border border-line bg-surface p-5">
                <div className="flex flex-wrap items-start gap-4">
                  <Avatar name={user.name} userId={user.user_id} size="lg" />
                  <div className="min-w-0 flex-1">
                    <h1 className="text-2xl font-semibold">{user.name}</h1>
                    <p className="text-muted">@{user.username}</p>
                    <p className="mt-1">{user.programme}, Year {user.year}</p>
                    <p className="text-sm text-muted">{connection_count} connection{connection_count === 1 ? "" : "s"}</p>
                  </div>
                  {isMe
                    ? !editing && <Button variant="secondary" icon={<Pencil className="size-4" aria-hidden />} onClick={() => setEditing(true)}>Edit profile</Button>
                    : <RelationActions userId={user.user_id} relation={relation} />}
                </div>
                {user.bio && <p className="mt-4 whitespace-pre-wrap leading-relaxed">{user.bio}</p>}
                {user.skills.length > 0 && (
                  <ul aria-label="Skills" className="mt-4 flex flex-wrap gap-1.5">
                    {user.skills.map((s) => <li key={s}><Badge tone="primary">{s}</Badge></li>)}
                  </ul>
                )}
              </section>
              {isMe && editing && <EditProfile user={user} onDone={() => setEditing(false)} />}
              {!isMe && <Connection userId={user.user_id} />}
            </>
          );
        }}
      </QueryView>
    </div>
  );
}
