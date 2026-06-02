import React from "react";
import Link from "next/link";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Sidebar Nav */}
      <aside className="w-64 border-r border-slate-200 bg-white flex flex-col justify-between hidden md:flex sticky top-0 h-screen">
        <div>
          <div className="p-6 border-b border-slate-100 flex items-center gap-2">
            <span className="font-mono font-bold tracking-tight text-lg text-slate-900">
              TRUST//GRAPH
            </span>
          </div>
          <nav className="p-4 space-y-1">
            <Link
              href="/dashboard"
              className="flex items-center gap-3 px-3 py-2 text-sm font-medium rounded-md bg-slate-50 text-slate-900 transition-all duration-150 ease-in-out"
            >
              <span className="font-mono text-xs text-slate-400">/01</span>
              Reputation Panel
            </Link>
            <Link
              href="/dashboard/milestones"
              className="flex items-center gap-3 px-3 py-2 text-sm font-medium rounded-md text-slate-600 hover:text-slate-900 hover:bg-slate-50 transition-all duration-150 ease-in-out"
            >
              <span className="font-mono text-xs text-slate-400">/02</span>
              Milestone Ledger
            </Link>
            <Link
              href="/dashboard/badges"
              className="flex items-center gap-3 px-3 py-2 text-sm font-medium rounded-md text-slate-600 hover:text-slate-900 hover:bg-slate-50 transition-all duration-150 ease-in-out"
            >
              <span className="font-mono text-xs text-slate-400">/03</span>
              Badge Generator
            </Link>
          </nav>
        </div>

        <div className="p-4 border-t border-slate-100 bg-slate-50/50">
          <div className="flex flex-col gap-1.5">
            <span className="text-[10px] font-mono text-slate-400">AUTHENTICATED IDENTITY</span>
            <span className="text-xs font-bold text-slate-800 font-mono truncate select-all">
              76da89fe-832d-4112-a894-27489bb289cf
            </span>
            <Link
              href="/"
              className="text-[10px] font-mono text-slate-500 hover:text-slate-800 transition-all duration-150 ease-in-out underline mt-1"
            >
              Disconnect Node
            </Link>
          </div>
        </div>
      </aside>

      {/* Main Workspace Frame */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="border-b border-slate-200 bg-white py-4 px-6 flex justify-between items-center md:hidden">
          <span className="font-mono font-bold tracking-tight text-lg text-slate-900">
            TRUST//GRAPH
          </span>
          <nav className="flex gap-4">
            <Link href="/dashboard" className="text-xs font-medium text-slate-600">Panel</Link>
            <Link href="/dashboard/milestones" className="text-xs font-medium text-slate-600">Ledger</Link>
            <Link href="/dashboard/badges" className="text-xs font-medium text-slate-600">Badges</Link>
          </nav>
        </header>
        <main className="flex-1 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
}
