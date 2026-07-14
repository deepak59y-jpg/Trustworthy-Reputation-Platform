"use client";

import React, { Suspense, useState } from "react";
import { signIn } from "next-auth/react";
import { useRouter, useSearchParams } from "next/navigation";

function SignInForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const callbackUrl = searchParams.get("callbackUrl") || "/dashboard";

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);

    const result = await signIn("credentials", {
      username,
      password,
      redirect: false,
    });

    setSubmitting(false);
    if (!result || result.error) {
      setError("Invalid username or password.");
      return;
    }
    router.push(callbackUrl);
    router.refresh();
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-white px-6">
      <div className="w-full max-w-sm border border-slate-200 rounded-md p-8 bg-white">
        <span className="font-mono text-xs text-slate-400">TRUST//GRAPH</span>
        <h1 className="text-xl font-bold text-slate-900 mt-1 mb-6 font-mono tracking-tight">
          Sign in to your console
        </h1>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-mono text-slate-500 uppercase mb-1">
              Username
            </label>
            <input
              className="w-full bg-slate-50 border border-slate-200 rounded px-3 py-2 text-sm text-slate-800 focus:outline-none focus:ring-1 focus:ring-slate-400"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-mono text-slate-500 uppercase mb-1">
              Password
            </label>
            <input
              type="password"
              className="w-full bg-slate-50 border border-slate-200 rounded px-3 py-2 text-sm text-slate-800 focus:outline-none focus:ring-1 focus:ring-slate-400"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
            />
          </div>
          {error && <p className="text-xs text-red-600 font-mono">{error}</p>}
          <button
            type="submit"
            disabled={submitting}
            className="w-full bg-slate-800 text-white text-xs font-semibold py-2.5 rounded hover:bg-slate-700 transition-all duration-150 ease-in-out font-mono disabled:opacity-50"
          >
            {submitting ? "AUTHENTICATING..." : "SIGN IN"}
          </button>
        </form>
        <p className="text-[10px] text-slate-400 mt-6 font-mono leading-relaxed">
          Demo accounts: user1 / user2 (password: password123)
        </p>
      </div>
    </div>
  );
}

export default function SignInPage() {
  return (
    <Suspense fallback={null}>
      <SignInForm />
    </Suspense>
  );
}
