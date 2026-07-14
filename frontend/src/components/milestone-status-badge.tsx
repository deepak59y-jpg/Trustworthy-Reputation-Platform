import React from "react";

import type { Milestone } from "@/lib/types";

const STYLES: Record<string, string> = {
  Proposed: "bg-slate-100 text-slate-800",
  Active: "bg-slate-100 text-slate-800",
  DeliveredOnTime: "bg-emerald-50 text-emerald-800",
  DeliveredLate: "bg-amber-50 text-amber-800",
  Missed: "bg-red-50 text-red-800",
  Disputed: "bg-red-50 text-red-800",
};

export function MilestoneStatusBadge({ milestone }: { milestone: Milestone }) {
  let key: string = milestone.status;
  let label: string = milestone.status.toUpperCase();

  if (milestone.status === "Delivered") {
    key = milestone.on_time ? "DeliveredOnTime" : "DeliveredLate";
    label = milestone.on_time ? "DELIVERED (ON TIME)" : "DELIVERED (LATE)";
  }

  return (
    <span className={`px-2 py-0.5 rounded font-semibold text-[10px] ${STYLES[key] ?? STYLES.Proposed}`}>
      {label}
    </span>
  );
}
