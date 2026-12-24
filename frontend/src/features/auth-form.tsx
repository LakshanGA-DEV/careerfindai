"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { Button, Neon } from "@/components/ui/basics";
import { Field, Input } from "@/components/ui/form";
import { submitDraft } from "@/features/quick-start";
import { api, ApiError, errorText } from "@/lib/api";
import { readDraft } from "@/lib/draft";
import type { Me } from "@/lib/types";
import { resetData } from "@/lib/use-data";

/** Only paths inside this site may be used after signing in. */
export function safeNext(value: string | null): string {
  return value && /^\/(?![/\\])/.test(value) ? value : "/";
}

export function AuthForm({ mode }: { mode: "login" | "signup" }) {
  const isSignup = mode === "signup";
  const router = useRouter();
  const params = useSearchParams();
  const next = safeNext(params.get("next"));
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);

  const submit = async (form: FormData) => {
    const name = String(form.get("name") ?? "").trim();
    const email = String(form.get("email") ?? "").trim();
    const password = String(form.get("password") ?? "");
    const problems: Record<string, string> = {};
    if (isSignup && !name) problems.name = "Enter your name";
    if (!/^\S+@\S+\.\S+$/.test(email)) problems.email = "Enter a valid email address";
    if (isSignup ? password.length < 10 : !password) problems.password = isSignup ? "Use at least 10 characters" : "Enter your password";
    setErrors(problems);
    if (Object.keys(problems).length) return;
    setBusy(true);
    try {
      const me = await api<Me>(isSignup ? "/auth/signup" : "/auth/login", { body: isSignup ? { name, email, password } : { email, password } });
      const draft = readDraft();
      if (draft && !me.onboarded) await submitDraft(draft);
      await resetData();
      router.push(!draft && !me.onboarded ? "/" : next);
    } catch (error) {
      const fields = error instanceof ApiError ? Object.fromEntries(error.fields.map((f) => [f.field, f.message])) : {};
      setErrors({ ...fields, form: errorText(error) });
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-md pt-6 sm:pt-12">
      <Neon className="p-6 sm:p-8">
        <h1 className="text-3xl font-semibold">{isSignup ? "Create your account" : "Welcome back"}</h1>
        <p className="text-muted mt-2">{isSignup ? "It keeps your profile, plan and progress together. Free, with no card needed." : "Sign in to continue where you stopped."}</p>
        <form
          noValidate
          className="mt-6 space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            void submit(new FormData(e.currentTarget));
          }}
        >
          {isSignup && (
            <Field label="Name" error={errors.name}>
              {(ids) => <Input {...ids} name="name" autoComplete="name" />}
            </Field>
          )}
          <Field label="Email" error={errors.email}>
            {(ids) => <Input {...ids} name="email" type="email" autoComplete="email" inputMode="email" />}
          </Field>
          <Field label="Password" error={errors.password} hint={isSignup ? "At least 10 characters. A few unrelated words work well." : undefined}>
            {(ids) => <Input {...ids} name="password" type="password" autoComplete={isSignup ? "new-password" : "current-password"} />}
          </Field>
          {errors.form && (
            <p role="alert" className="text-[#ff8fa3]">
              {errors.form}
            </p>
          )}
          <Button type="submit" size="lg" busy={busy} className="w-full">
            {isSignup ? "Create account" : "Sign in"}
          </Button>
        </form>
        <p className="text-muted mt-6 text-center">
          {isSignup ? "Already have an account?" : "New here?"}{" "}
          <Link className="text-solar font-medium hover:underline" href={`${isSignup ? "/login" : "/signup"}?next=${encodeURIComponent(next)}`}>
            {isSignup ? "Sign in" : "Create an account"}
          </Link>
        </p>
      </Neon>
    </div>
  );
}
