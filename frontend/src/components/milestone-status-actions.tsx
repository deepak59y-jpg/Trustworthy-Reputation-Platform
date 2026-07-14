"use client";

import React, { useState, useTransition } from "react";

import { updateMilestoneStatusAction } from "@/app/(dashboard)/dashboard/actions";
import type { Milestone, MilestoneStatus } from "@/lib/types";

export function MilestoneStatusActions({
  milestone,
  currentUserId,
}: {
  milestone: Milestone;
  currentUserId: string;
}) {
  const [isPending, startTransition] = useTransition();
  const [error, setError] = useState<string | null>(null);

  const isProvider = milestone.provider_id === currentUserId;
  const isClient = milestone.client_id === currentUserId;
  const isOverdue = new Date(milestone.deadline).getTime() < Date.now();

  function runTransition(newStatus: MilestoneStatus) {
    setError(null);
    startTransition(async () => {
      const result = await updateMilestoneStatusAction(milestone.id, newStatus);
      if (!result.ok) {
        setError(result.error ?? "Action failed.");
      }
    });
  }

  const actions: { label: string; status: MilestoneStatus }[] = [];

  if (milestone.status === "Proposed" && isProvider) {
    actions.push({ label: "Accept", status: "Active" });
  }
  if (milestone.status === "Active" && isProvider) {
    actions.push({ label: "Submit Deliverable", status: "Delivered" });
  }
  if (milestone.status === "Active" && isOverdue) {
    actions.push({ label: "Mark Missed", status: "Missed" });
  }
  if ((milestone.status === "Active" || milestone.status === "Delivered") && isClient) {
    actions.push({ label: "Dispute", status: "Disputed" });
  }

  if (actions.length === 0) {
    return <span className="text-slate-400">Locked</span>;
  }

  return (
    <div className="flex flex-col items-end gap-1">
      <div className="flex gap-3 justify-end">
        {actions.map((a) => (
          <button
            key={a.status}
            disabled={isPending}
            onClick={() => runTransition(a.status)}
            className="text-slate-800 font-bold hover:underline transition-all duration-150 ease-in-out disabled:opacity-50"
          >
            {a.label}
          </button>
        ))}
      </div>
      {error && <span className="text-red-600 text-[10px]">{error}</span>}
    </div>
  );
}
