import React from "react";

interface ReputationResponse {
  user_id: string;
  metrics: {
    global_reputation_score: number;
    network_percentile: number;
    delivery_velocity: number;
    dispute_rate: number;
  };
  last_updated: string;
}

const defaultRep = (userId: string): ReputationResponse => ({
  user_id: userId,
  metrics: {
    global_reputation_score: 0.08421,
    network_percentile: 94.6,
    delivery_velocity: 0.982,
    dispute_rate: 0.015,
  },
  last_updated: new Date().toISOString(),
});

async function getDashboardReputation(userId: string): Promise<ReputationResponse> {
  try {
    const res = await fetch(`http://localhost:8000/api/v1/reputation/${userId}`, {
      cache: "no-store",
    });
    if (!res.ok) return defaultRep(userId);
    return await res.json();
  } catch {
    return defaultRep(userId);
  }
}

export default async function DashboardPage() {
  const defaultUser = "76da89fe-832d-4112-a894-27489bb289cf";
  const data = await getDashboardReputation(defaultUser);

  return (
    <div className="p-8 max-w-6xl mx-auto w-full">
      {/* Upper Quadrant Widget Frame (EigenTrust Reputation Display) */}
      <div className="border border-slate-200 rounded-md p-6 bg-white mb-8 flex flex-col md:flex-row md:items-center md:justify-between gap-6">
        <div>
          <span className="font-mono text-xs text-slate-400">ACTIVE GLOBAL CALCULATION</span>
          <h1 className="text-2xl font-bold text-slate-900 mt-1 font-mono tracking-tight select-all">
            {defaultUser}
          </h1>
          <p className="text-sm text-slate-500 mt-2">
            Reputation converges dynamically according to incoming peer weight distribution matrices.
          </p>
        </div>
        <div className="flex gap-10">
          <div>
            <span className="text-[10px] font-mono text-slate-400 block uppercase">EIGENTRUST SCORE</span>
            <span className="text-4xl font-extrabold tracking-tight text-slate-900 font-mono mt-1 block">
              {data.metrics.global_reputation_score}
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
          <button className="bg-slate-800 text-white text-xs font-semibold py-1.5 px-3 rounded hover:bg-slate-700 transition-all duration-150 ease-in-out font-mono">
            + NEW MILESTONE
          </button>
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
              <tr>
                <td className="py-4 font-bold text-slate-900">Scaffold Core Data Layer API</td>
                <td className="py-4">Provider</td>
                <td className="py-4">2026-06-15T18:00:00Z</td>
                <td className="py-4 text-right">
                  <span className="bg-slate-100 text-slate-800 px-2 py-0.5 rounded font-semibold text-[10px]">
                    ACTIVE
                  </span>
                </td>
              </tr>
              <tr>
                <td className="py-4 font-bold text-slate-900">NumPy Matrix Integration</td>
                <td className="py-4">Provider</td>
                <td className="py-4">2026-06-20T12:00:00Z</td>
                <td className="py-4 text-right">
                  <span className="bg-slate-100 text-slate-800 px-2 py-0.5 rounded font-semibold text-[10px]">
                    PROPOSED
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
