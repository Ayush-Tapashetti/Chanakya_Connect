import { useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";

import { LogoMark } from "../components/AppShell";
import { ProfileFields } from "../components/ProfileFields";
import { Alert } from "../components/ui/Alert";
import { Button } from "../components/ui/Button";
import { TextField } from "../components/ui/Field";
import { useAuth } from "../hooks/useAuth";
import { useMutation } from "../hooks/useApi";
import * as api from "../lib/api";
import { mapServerError, validateAccount, validateProfileValues } from "../lib/forms";
import type { FieldErrors, ProfileValues } from "../lib/forms";
import { parseSkills } from "../lib/format";

const EMPTY_PROFILE: ProfileValues = { name: "", programme: "", year: "", bio: "", skills: "" };

/** A path to return to after login, only if it is a local one. */
function safeDestination(state: unknown): string {
  const from = (state as { from?: unknown } | null)?.from;
  return typeof from === "string" && from.startsWith("/") && !from.startsWith("//") ? from : "/";
}

/** The brand panel: a tiny network with one highlighted chain of introductions. */
function Constellation() {
  return (
    <svg viewBox="0 0 360 220" className="w-full max-w-md" role="img"
         aria-label="A small network. You reach Kiran through Ravi and Meera: three introductions.">
      <g className="stroke-line" strokeWidth="2">
        <path d="M40 150 L110 70 M110 70 L200 120 M200 120 L290 50 M110 70 L150 180 M200 120 L150 180 M290 50 L320 150 M200 120 L260 190" />
      </g>
      <path d="M40 150 L110 70 L200 120 L290 50" className="fill-none stroke-primary" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" />
      {[[40, 150], [110, 70], [200, 120], [290, 50]].map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r="11" className="fill-primary" />
      ))}
      {[[150, 180], [320, 150], [260, 190]].map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r="8" className="fill-surface stroke-line" strokeWidth="2" />
      ))}
      <g className="fill-ink font-display text-[13px]" textAnchor="middle">
        <text x="40" y="180">You</text><text x="110" y="48">Ravi</text>
        <text x="200" y="148">Meera</text><text x="290" y="28">Kiran</text>
      </g>
    </svg>
  );
}

export default function AuthPage({ mode }: { mode: "login" | "signup" }) {
  const { state, setUser } = useAuth();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [profile, setProfile] = useState<ProfileValues>(EMPTY_PROFILE);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [general, setGeneral] = useState<string | null>(null);
  const submit = useMutation(async () => {
    if (mode === "login") return api.login({ username, password });
    return api.signup({
      username, password, name: profile.name, programme: profile.programme,
      year: Number(profile.year), bio: profile.bio, skills: parseSkills(profile.skills),
    });
  });

  if (state.status === "authenticated") return <Navigate to={safeDestination(location.state)} replace />;
  const signup = mode === "signup";

  async function onSubmit(e: FormEvent): Promise<void> {
    e.preventDefault();
    const found = signup
      ? { ...validateAccount(username, password), ...validateProfileValues(profile, parseSkills(profile.skills)) }
      : {
          ...(username.trim() ? {} : { username: "Enter your username." }),
          ...(password ? {} : { password: "Enter your password." }),
        };
    setErrors(found);
    setGeneral(null);
    if (Object.keys(found).length > 0) return; // inputs stay as typed
    const res = await submit.mutate(undefined);
    if (res.ok) return setUser(res.data);
    const mapped = mapServerError(res.error);
    setErrors(mapped.fields);
    setGeneral(mapped.general);
  }

  return (
    <div className="mx-auto grid min-h-dvh max-w-5xl items-center gap-10 px-4 py-10 lg:grid-cols-[1fr_26rem]">
      <section className="hidden lg:block">
        <div className="flex items-center gap-2 font-display text-lg font-semibold"><LogoMark /> Chanakya Connect</div>
        <h1 className="mt-6 max-w-md text-4xl font-semibold leading-tight">See how you are connected to everyone on campus.</h1>
        <p className="mt-3 max-w-md text-muted">
          Share project ideas, read what your connections are building, and find the shortest chain of introductions to any student.
        </p>
        <div className="mt-8"><Constellation /></div>
      </section>

      <section className="rounded-card border border-line bg-surface p-6 shadow-sm">
        <h2 className="text-2xl font-semibold">{signup ? "Create your account" : "Log in"}</h2>
        <form onSubmit={(e) => void onSubmit(e)} noValidate className="mt-5 space-y-4">
          {general && <Alert tone="danger" live="alert">{general}</Alert>}
          <TextField label="Username" value={username} error={errors["username"]} autoComplete="username"
                     autoCapitalize="none" onChange={(e) => setUsername(e.target.value)} />
          <TextField label="Password" type="password" value={password} error={errors["password"]}
                     autoComplete={signup ? "new-password" : "current-password"}
                     hint={signup ? "At least 8 characters." : undefined} onChange={(e) => setPassword(e.target.value)} />
          {signup && <ProfileFields values={profile} errors={errors} onChange={setProfile} />}
          <Button type="submit" className="w-full" pending={submit.isPending}>{signup ? "Create account" : "Log in"}</Button>
        </form>
        <p className="mt-5 text-sm text-muted">
          {signup ? "Already have an account? " : "New to Chanakya Connect? "}
          <Link to={signup ? "/login" : "/signup"} className="font-medium text-primary hover:underline">
            {signup ? "Log in" : "Create an account"}
          </Link>
        </p>
      </section>
    </div>
  );
}
