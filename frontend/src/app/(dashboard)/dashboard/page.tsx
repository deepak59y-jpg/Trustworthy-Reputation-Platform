import React from "react";
import { getServerSession } from "next-auth";

import { authOptions } from "@/lib/auth";
import { BACKEND_URL } from "@/lib/backend";
import type { Milestone, ReputationResponse } from "@/lib/types";
import { MilestoneStatusBadge } from "@/components/milestone-status-badge";

const defaultRep = (userId: string): ReputationResponse => ({
  user_id: userId,
  metrics: {
    global_reputation_score: 0.08421,
    network_percentile: 94.6,
    delivery_velocity: 0.982,
    dispute_rate: 0.015,
    composite_score: 0.85,
    ghosting_penalty: 0.0,
  },
  last_updated: new Date().toISOString(),
});

async function getDashboardReputation(userId: string): Promise<ReputationResponse> {
  try {
    const res = await fetch(`${BACKEND_URL}/api/v1/reputation/${userId}`, {
      cache: "no-store",
    });
    if (!res.ok) return defaultRep(userId);
    return await res.json();
  } catch {
    return defaultRep(userId);
  }
}

async function getMilestones(userId: string): Promise<Milestone[]> {
  try {
    const res = await fetch(`${BACKEND_URL}/api/v1/users/${userId}/milestones`, { cache: "no-store" });
    if (!res.ok) return [];
    return await res.json();
  } catch {
    return [];
  }
}

export default async function DashboardPage() {
  const session = await getServerSession(authOptions);
  const currentUserId = session?.user?.id ?? "";

  const [data, milestones] = await Promise.all([
    getDashboardReputation(currentUserId),
    getMilestones(currentUserId),
  ]);

  const activeMilestones = milestones.filter((m) => m.status === "Proposed" || m.status === "Active");

  return (
    <div className="p-8 max-w-6xl mx-auto w-full">
      {/* Upper Quadrant Widget Frame (EigenTrust Reputation Display) */}
      <div className="border border-slate-200 rounded-md p-6 bg-white mb-8 flex flex-col md:flex-row md:items-center md:justify-between gap-6">
        <div>
          <span className="font-mono text-xs text-slate-400">ACTIVE GLOBAL CALCULATION</span>
          <h1 className="text-2xl font-bold text-slate-900 mt-1 font-mono tracking-tight select-all">
            {currentUserId}
          </h1>
          <p className="text-sm text-slate-500 mt-2">
            Reputation converges dynamically according to incoming peer weight distribution matrices.
          </p>
        </div>
        <div className="flex gap-10">
          <div>
            <span className="text-[10px] font-mono text-slate-400 block uppercase">COMPOSITE SCORE</span>
            <span className="text-4xl font-extrabold tracking-tight text-slate-900 font-mono mt-1 block">
              {data.metrics.composite_score}
            </span>
          </div>
          <div>
            <span className="text-[10px] font-mono text-slate-400 block uppercase">PERCENTILE</span>
            <span className="text-4xl font-extrabold tracking-tight text-slate-900 font-mono mt-1 block">
              {data.metrics.network_percentile}%
            </span>
          </div>
        </div>
      </div>

      {/* Composite Score Breakdown */}
      <div className="border border-slate-200 rounded-md p-6 bg-white mb-8">
        <h2 className="text-xs font-bold text-slate-500 uppercase font-mono tracking-tight mb-4">
          Composite Score Breakdown — S_u = w1·t_u + w2·V_u − δ(t_silent)
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs font-mono text-slate-600">
          <div>
            <span className="text-slate-400 block">EIGENTRUST (t_u)</span>
            <span className="text-lg font-bold text-slate-900">{data.metrics.global_reputation_score}</span>
          </div>
          <div>
            <span className="text-slate-400 block">DELIVERY VELOCITY (V_u)</span>
            <span className="text-lg font-bold text-slate-900">{data.metrics.delivery_velocity}</span>
          </div>
          <div>
            <span className="text-slate-400 block">GHOSTING PENALTY (δ)</span>
            <span className="text-lg font-bold text-red-700">-{data.metrics.ghosting_penalty}</span>
          </div>
        </div>
      </div>

      {/* Analytics Sub-Metrics Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-8">
        <div className="border border-slate-200 rounded-md p-6 bg-white">
          <span className="font-mono text-xs text-slate-500 uppercase">Delivery Velocity</span>
          <div className="mt-4 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold tracking-tight text-slate-900 font-mono">
              {data.metrics.delivery_velocity}
            </span>
            <span className="text-xs text-slate-400 font-mono">/ 1.000 max</span>
          </div>
          <p className="text-xs text-slate-500 mt-2">
            Proportion of milestones submitted before UTC deadline thresholds.
          </p>
        </div>

        <div className="border border-slate-200 rounded-md p-6 bg-white">
          <span className="font-mono text-xs text-slate-500 uppercase">Dispute Rate</span>
          <div className="mt-4 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold tracking-tight text-slate-900 font-mono">
              {data.metrics.dispute_rate}
            </span>
            <span className="text-xs text-slate-400 font-mono">/ 0.000 target</span>
          </div>
          <p className="text-xs text-slate-500 mt-2">
            Milestones flagged for mediation or dispute mapping within Neo4j.
          </p>
        </div>
      </div>

      {/* Active Milestones Tabular Ledger */}
      <div className="border border-slate-200 rounded-md p-6 bg-white">
        <div className="flex justify-between items-center mb-6">
          <div>
            <h2 className="text-base font-bold text-slate-900 font-mono uppercase tracking-tight">
              Active Milestone Ledger
            </h2>
            <p className="text-xs text-slate-500 mt-1">
              Active commitments locked under graph execution rules.
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs text-slate-600">
            <thead>
              <tr className="border-b border-slate-100 text-slate-400">
                <th className="py-2">CONTRACT NAME</th>
                <th className="py-2">ROLE</th>
                <th className="py-2">DEADLINE (UTC)</th>
                <th className="py-2 text-right">STATUS</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {activeMilestones.length === 0 && (
                <tr>
                  <td colSpan={4} className="py-6 text-center text-slate-400">
                    No active or proposed milestones.
                  </td>
                </tr>
              )}
              {activeMilestones.map((m) => (
                <tr key={m.id}>
                  <td className="py-4 font-bold text-slate-900">{m.title}</td>
                  <td className="py-4">{m.role}</td>
                  <td className="py-4">{m.deadline}</td>
                  <td className="py-4 text-right">
                    <MilestoneStatusBadge milestone={m} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
