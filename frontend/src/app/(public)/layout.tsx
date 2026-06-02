import React from "react";
import Link from "next/link";

export default function PublicLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen flex flex-col bg-white">
      <header className="border-b border-slate-200 py-4 px-6 flex justify-between items-center bg-white sticky top-0 z-50">
        <div className="flex items-center gap-2">
          <span className="font-mono font-bold tracking-tight text-lg text-slate-900">
            TRUST//GRAPH
          </span>
        </div>
        <nav className="flex items-center gap-6">
          <Link href="/" className="text-sm font-medium text-slate-600 hover:text-slate-900 transition-all duration-150 ease-in-out">
            Home
          </Link>
          <Link href="/dashboard" className="text-sm font-semibold bg-slate-800 text-white px-3 py-1.5 rounded-md hover:bg-slate-700 transition-all duration-150 ease-in-out">
            Console
          </Link>
        </nav>
      </header>
      <main className="flex-1 flex flex-col">{children}</main>
      <footer className="border-t border-slate-200 py-6 text-center text-xs text-slate-500 font-mono">
        © 2026 PROJECT TRUSTGRAPH. ALL RIGHTS RESERVED.
      </footer>
    </div>
  );
}
