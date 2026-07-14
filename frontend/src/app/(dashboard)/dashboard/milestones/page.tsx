import React from "react";
import { getServerSession } from "next-auth";

import { authOptions } from "@/lib/auth";
import { BACKEND_URL } from "@/lib/backend";
import type { Milestone } from "@/lib/types";
import { MilestoneDrawer } from "@/components/milestone-drawer";
import { MilestoneStatusBadge } from "@/components/milestone-status-badge";
import { MilestoneStatusActions } from "@/components/milestone-status-actions";

async function getMilestones(userId: string): Promise<Milestone[]> {
  try {
    const res = await fetch(`${BACKEND_URL}/api/v1/users/${userId}/milestones`, { cache: "no-store" });
    if (!res.ok) return [];
    return await res.json();
  } catch {
    return [];
  }
}

async function getCounterpartOptions(currentUserId: string): Promise<{ id: string; username: string }[]> {
  try {
    const res = await fetch(`${BACKEND_URL}/api/v1/users`, { cache: "no-store" });
    if (!res.ok) return [];
    const users: { id: string; username: string }[] = await res.json();
    return users.filter((u) => u.id !== currentUserId);
  } catch {
    return [];
  }
}

export default async function MilestonesPage() {
  const session = await getServerSession(authOptions);
  const currentUserId = session?.user?.id ?? "";

  const [milestones, counterpartOptions] = await Promise.all([
    getMilestones(currentUserId),
    getCounterpartOptions(currentUserId),
  ]);

  return (
    <div className="p-8 max-w-6xl mx-auto w-full">
      <div className="flex justify-between items-center mb-8">
        <div>
          <span className="font-mono text-xs text-slate-400">TRANSACTION DATA LEDGER</span>
          <h1 className="text-2xl font-bold text-slate-900 mt-1 font-mono tracking-tight">
            Milestone Management
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Contractual delivery nodes tracked within our Neo4j graph schemas.
          </p>
        </div>
        <MilestoneDrawer counterpartOptions={counterpartOptions} />
      </div>

      <div className="border border-slate-200 rounded-md p-6 bg-white">
        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs text-slate-600">
            <thead>
              <tr className="border-b border-slate-100 text-slate-400">
                <th className="py-2">MILESTONE ID</th>
                <th className="py-2">TITLE</th>
                <th className="py-2">ROLE</th>
                <th className="py-2">COUNTERPART NODE</th>
                <th className="py-2">DEADLINE (UTC)</th>
                <th className="py-2">STATUS</th>
                <th className="py-2 text-right">ACTIONS</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {milestones.length === 0 && (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    No milestones yet. Propose one to get started.
                  </td>
                </tr>
              )}
              {milestones.map((m) => {
                const counterpartId = m.role === "Client" ? m.provider_id : m.client_id;
                return (
                  <tr key={m.id}>
                    <td className="py-4 font-bold select-all text-slate-900">{m.id.slice(0, 8)}</td>
                    <td className="py-4 font-bold text-slate-900">{m.title}</td>
                    <td className="py-4">{m.role}</td>
                    <td className="py-4 truncate max-w-[150px] select-all">{counterpartId}</td>
                    <td className="py-4">{m.deadline}</td>
                    <td className="py-4">
                      <MilestoneStatusBadge milestone={m} />
                    </td>
                    <td className="py-4 text-right">
                      <MilestoneStatusActions milestone={m} currentUserId={currentUserId} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
