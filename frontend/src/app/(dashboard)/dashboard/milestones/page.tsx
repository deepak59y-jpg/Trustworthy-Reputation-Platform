import React from "react";

export default function MilestonesPage() {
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
        <button className="bg-slate-800 text-white text-xs font-semibold py-2 px-4 rounded hover:bg-slate-700 transition-all duration-150 ease-in-out font-mono shadow-sm">
          + PROPOSE NEW MILESTONE
        </button>
      </div>

      <div className="border border-slate-200 rounded-md p-6 bg-white">
        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs text-slate-600">
            <thead>
              <tr className="border-b border-slate-100 text-slate-400">
                <th className="py-2">MILESTONE ID</th>
                <th className="py-2">TITLE</th>
                <th className="py-2">COUNTERPART NODE</th>
                <th className="py-2">DEADLINE (UTC)</th>
                <th className="py-2">STATUS</th>
                <th className="py-2 text-right">ACTIONS</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              <tr>
                <td className="py-4 font-bold select-all text-slate-900">m108-e4b9</td>
                <td className="py-4 font-bold text-slate-900">Scaffold Core Data Layer API</td>
                <td className="py-4 truncate max-w-[150px] select-all">31bfa98e-473d-4952-b138-164789b7aa12</td>
                <td className="py-4">2026-06-15T18:00:00Z</td>
                <td className="py-4">
                  <span className="bg-slate-100 text-slate-800 px-2 py-0.5 rounded font-semibold text-[10px]">
                    ACTIVE
                  </span>
                </td>
                <td className="py-4 text-right">
                  <button className="text-slate-800 font-bold hover:underline transition-all duration-150 ease-in-out">
                    Submit Deliverable
                  </button>
                </td>
              </tr>
              <tr>
                <td className="py-4 font-bold select-all text-slate-900">m109-8fac</td>
                <td className="py-4 font-bold text-slate-900">NumPy Matrix Integration</td>
                <td className="py-4 truncate max-w-[150px] select-all">31bfa98e-473d-4952-b138-164789b7aa12</td>
                <td className="py-4">2026-06-20T12:00:00Z</td>
                <td className="py-4">
                  <span className="bg-slate-100 text-slate-800 px-2 py-0.5 rounded font-semibold text-[10px]">
                    PROPOSED
                  </span>
                </td>
                <td className="py-4 text-right">
                  <span className="text-slate-400">Awaiting Approval</span>
                </td>
              </tr>
              <tr>
                <td className="py-4 font-bold select-all text-slate-900">m102-09ba</td>
                <td className="py-4 font-bold text-slate-900">Initialize Next.js App Shell</td>
                <td className="py-4 truncate max-w-[150px] select-all">31bfa98e-473d-4952-b138-164789b7aa12</td>
                <td className="py-4">2026-06-02T12:00:00Z</td>
                <td className="py-4">
                  <span className="bg-emerald-50 text-emerald-800 px-2 py-0.5 rounded font-semibold text-[10px]">
                    DELIVERED (ON TIME)
                  </span>
                </td>
                <td className="py-4 text-right">
                  <span className="text-slate-400">Locked</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
