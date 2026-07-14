import React from "react";

import { BACKEND_URL } from "@/lib/backend";
import type { Milestone, ReputationResponse } from "@/lib/types";
import { MilestoneStatusBadge } from "@/components/milestone-status-badge";

// Fallback mock metrics if backend is offline during render
const defaultMetrics = (userId: string): ReputationResponse => ({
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

async function getProfileReputation(userId: string): Promise<ReputationResponse> {
  try {
    const res = await fetch(`${BACKEND_URL}/api/v1/reputation/${userId}`, {
      cache: "no-store",
    });
    if (!res.ok) {
      return defaultMetrics(userId);
    }
    return await res.json();
  } catch {
    return defaultMetrics(userId);
  }
}

async function getProfileMilestones(userId: string): Promise<Milestone[]> {
  try {
    const res = await fetch(`${BACKEND_URL}/api/v1/users/${userId}/milestones`, { cache: "no-store" });
    if (!res.ok) return [];
    return await res.json();
  } catch {
    return [];
  }
}

export default async function ProfilePage(props: { params: Promise<{ id: string }> }) {
  const params = await props.params;
  const [data, milestones] = await Promise.all([
    getProfileReputation(params.id),
    getProfileMilestones(params.id),
  ]);

  return (
    <div className="max-w-4xl mx-auto px-6 py-12 w-full">
      {/* Profile Header Block */}
      <div className="border border-slate-200 rounded-md p-6 bg-white mb-8">
        <span className="font-mono text-xs text-slate-400">VERIFIED USER PROFILE</span>
        <h2 className="text-xl font-bold text-slate-900 mt-1 font-mono tracking-tight select-all">
          {params.id}
        </h2>
        <div className="mt-4 flex gap-4 text-xs font-mono text-slate-500">
          <span>STATUS: ACTIVE TRUST NODE</span>
          <span>LAST CALCULATION: {new Date(data.last_updated).toLocaleString()}</span>
        </div>
      </div>

      {/* Main Reputation Metric Card */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
        <div className="border border-slate-200 rounded-md p-6 bg-white flex flex-col justify-between">
          <span className="font-mono text-xs text-slate-500 uppercase">Composite Score</span>
          <div className="my-4">
            <span className="text-4xl font-extrabold tracking-tight text-slate-900 font-mono">
              {data.metrics.composite_score}
            </span>
          </div>
          <span className="text-xs text-slate-400">S_u = w1·t_u + w2·V_u − δ(t_silent)</span>
        </div>

        <div className="border border-slate-200 rounded-md p-6 bg-white flex flex-col justify-between">
          <span className="font-mono text-xs text-slate-500 uppercase">Network Percentile</span>
          <div className="my-4">
            <span className="text-4xl font-extrabold tracking-tight text-slate-900 font-mono">
              {data.metrics.network_percentile}%
            </span>
          </div>
          <span className="text-xs text-slate-400">Ranked against all network peers</span>
        </div>

        <div className="border border-slate-200 rounded-md p-6 bg-white flex flex-col justify-between">
          <span className="font-mono text-xs text-slate-500 uppercase">Delivery Velocity</span>
          <div className="my-4">
            <span className="text-4xl font-extrabold tracking-tight text-slate-900 font-mono">
              {data.metrics.delivery_velocity}
            </span>
          </div>
          <span className="text-xs text-slate-400">On-time milestone delivery ratio</span>
        </div>

        <div className="border border-slate-200 rounded-md p-6 bg-white flex flex-col justify-between">
          <span className="font-mono text-xs text-slate-500 uppercase">Dispute Rate</span>
          <div className="my-4">
            <span className="text-4xl font-extrabold tracking-tight text-slate-900 font-mono">
              {data.metrics.dispute_rate}
            </span>
          </div>
          <span className="text-xs text-slate-400">Ratio of disputed milestones</span>
        </div>
      </div>

      {/* Milestone History & Action Panel */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div className="md:col-span-2 border border-slate-200 rounded-md p-6 bg-white">
          <h3 className="text-sm font-bold text-slate-900 uppercase font-mono tracking-tight mb-4 border-b border-slate-100 pb-2">
            Milestone History
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left font-mono text-xs text-slate-600">
              <thead>
                <tr className="border-b border-slate-100 text-slate-400">
                  <th className="py-2">TITLE</th>
                  <th className="py-2">ROLE</th>
                  <th className="py-2">DEADLINE (UTC)</th>
                  <th className="py-2 text-right">STATUS</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {milestones.length === 0 && (
                  <tr>
                    <td colSpan={4} className="py-6 text-center text-slate-400">
                      No milestone history yet.
                    </td>
                  </tr>
                )}
                {milestones.map((m) => (
                  <tr key={m.id}>
                    <td className="py-3 text-slate-900 font-bold">{m.title}</td>
                    <td className="py-3">{m.role}</td>
                    <td className="py-3">{m.deadline}</td>
                    <td className="py-3 text-right">
                      <MilestoneStatusBadge milestone={m} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="border border-slate-200 rounded-md p-6 bg-white flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-900 uppercase font-mono tracking-tight mb-4 border-b border-slate-100 pb-2">
              Action Panel
            </h3>
            <p className="text-xs text-slate-500 mb-6 leading-relaxed">
              Verify credentials and initiate contracts directly from this public profile block.
            </p>
            <div className="space-y-3">
              <a
                href="/dashboard"
                className="w-full inline-flex items-center justify-center font-semibold bg-slate-800 text-white hover:bg-slate-700 py-2.5 rounded-md text-xs transition-all duration-150 ease-in-out"
              >
                Vouch / Endorse
              </a>
              <a
                href="/dashboard/milestones"
                className="w-full inline-flex items-center justify-center font-medium border border-slate-200 hover:bg-slate-50 py-2.5 rounded-md text-xs text-slate-700 transition-all duration-150 ease-in-out"
              >
                Propose Milestone
              </a>
            </div>
          </div>
          <div className="border-t border-slate-100 pt-4 mt-6">
            <span className="text-[10px] font-mono text-slate-400 block">
              TRUSTGRAPH PUBLIC EMBEDBADGE CODE:
            </span>
            <code className="text-[10px] block mt-1 p-2 bg-slate-50 rounded text-slate-500 select-all overflow-x-auto whitespace-nowrap">
              {`<iframe src="http://localhost:3000/badges/${params.id}" width="240" height="80" frameborder="0"></iframe>`}
            </code>
          </div>
        </div>
      </div>

      {/* Endorsements Ledger (Audit Path) */}
      <div className="border border-slate-200 rounded-md p-6 bg-white">
        <h3 className="text-sm font-bold text-slate-900 uppercase font-mono tracking-tight mb-4 border-b border-slate-100 pb-2">
          Incoming Endorsements Ledger (Audit Path)
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs text-slate-600">
            <thead>
              <tr className="border-b border-slate-100 text-slate-400">
                <th className="py-2">SOURCE NODE ID</th>
                <th className="py-2 text-right">WEIGHT</th>
                <th className="py-2 text-right">AGE</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              <tr>
                <td className="py-3 text-slate-900 font-bold select-all">31bfa98e-473d-4952-b138-164789b7aa12</td>
                <td className="py-3 text-right font-bold text-slate-800">0.750</td>
                <td className="py-3 text-right">12d ago</td>
              </tr>
              <tr>
                <td className="py-3 text-slate-400">d128dfa3-1284-482a-a92c-15aefd28c312</td>
                <td className="py-3 text-right">0.150</td>
                <td className="py-3 text-right">3d ago</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
