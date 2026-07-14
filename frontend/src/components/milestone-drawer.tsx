"use client";

import React, { useActionState, useEffect, useRef, useState } from "react";

import { createMilestoneAction, type ActionResult } from "@/app/(dashboard)/dashboard/actions";

const initialState: ActionResult = { ok: true };

export function MilestoneDrawer({
  counterpartOptions,
}: {
  counterpartOptions: { id: string; username: string }[];
}) {
  const [open, setOpen] = useState(false);
  const [state, formAction, isPending] = useActionState(createMilestoneAction, initialState);
  const formRef = useRef<HTMLFormElement>(null);

  useEffect(() => {
    if (state === initialState) return;
    if (state.ok) {
      setOpen(false);
      formRef.current?.reset();
    }
  }, [state]);

  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className="bg-slate-800 text-white text-xs font-semibold py-2 px-4 rounded hover:bg-slate-700 transition-all duration-150 ease-in-out font-mono shadow-sm"
      >
        + PROPOSE NEW MILESTONE
      </button>

      {/* Backdrop */}
      <div
        className={`fixed inset-0 bg-slate-900/20 z-40 transition-opacity duration-300 ${
          open ? "opacity-100 pointer-events-auto" : "opacity-0 pointer-events-none"
        }`}
        onClick={() => setOpen(false)}
      />

      {/* Slide-out drawer */}
      <div
        className={`fixed top-0 right-0 h-full w-full max-w-sm bg-white border-l border-slate-200 z-50 shadow-lg transition-transform duration-300 ease-in-out flex flex-col ${
          open ? "translate-x-0" : "translate-x-full"
        }`}
      >
        <div className="p-6 border-b border-slate-100 flex items-center justify-between">
          <div>
            <span className="font-mono text-xs text-slate-400">NEW CONTRACT NODE</span>
            <h2 className="text-base font-bold text-slate-900 font-mono tracking-tight mt-1">
              Propose Milestone
            </h2>
          </div>
          <button
            onClick={() => setOpen(false)}
            className="text-slate-400 hover:text-slate-800 text-sm font-mono"
            aria-label="Close"
          >
            ✕
          </button>
        </div>

        <form ref={formRef} action={formAction} className="p-6 space-y-5 flex-1 overflow-y-auto">
          <div>
            <label className="block text-xs font-mono text-slate-500 uppercase mb-1">
              Counterpart
            </label>
            <select
              name="counterpartId"
              required
              className="w-full bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 font-mono text-xs text-slate-700"
            >
              <option value="">Select a user…</option>
              {counterpartOptions.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.username} ({u.id.slice(0, 8)}…)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-mono text-slate-500 uppercase mb-1">
              Your role on this milestone
            </label>
            <div className="flex gap-4 text-xs font-mono text-slate-700">
              <label className="flex items-center gap-1.5">
                <input type="radio" name="actorRole" value="Provider" defaultChecked />
                Provider (delivering)
              </label>
              <label className="flex items-center gap-1.5">
                <input type="radio" name="actorRole" value="Client" />
                Client (receiving)
              </label>
            </div>
          </div>

          <div>
            <label className="block text-xs font-mono text-slate-500 uppercase mb-1">
              Title
            </label>
            <input
              type="text"
              name="title"
              required
              minLength={3}
              maxLength={120}
              placeholder="Scaffold Core Data Layer API"
              className="w-full bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 font-mono text-xs text-slate-700"
            />
          </div>

          <div>
            <label className="block text-xs font-mono text-slate-500 uppercase mb-1">
              Deadline (local time)
            </label>
            <input
              type="datetime-local"
              name="deadline"
              required
              className="w-full bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 font-mono text-xs text-slate-700"
            />
          </div>

          {!state.ok && state.error && (
            <p className="text-xs text-red-600 font-mono">{state.error}</p>
          )}

          <button
            type="submit"
            disabled={isPending}
            className="w-full bg-slate-800 text-white text-xs font-semibold py-2.5 rounded hover:bg-slate-700 transition-all duration-150 ease-in-out font-mono disabled:opacity-50"
          >
            {isPending ? "SUBMITTING..." : "CREATE MILESTONE"}
          </button>
        </form>
      </div>
    </>
  );
}
