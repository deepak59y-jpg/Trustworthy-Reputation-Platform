import React from "react";

export default function ProfileLoading() {
  return (
    <div className="max-w-4xl mx-auto px-6 py-12 w-full animate-pulse">
      {/* Header Skeleton */}
      <div className="border border-slate-200 rounded-md p-6 bg-slate-50 mb-8 h-32"></div>

      {/* Metrics Grid Skeleton */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
        <div className="border border-slate-200 rounded-md p-6 bg-slate-50 h-32"></div>
        <div className="border border-slate-200 rounded-md p-6 bg-slate-50 h-32"></div>
        <div className="border border-slate-200 rounded-md p-6 bg-slate-50 h-32"></div>
        <div className="border border-slate-200 rounded-md p-6 bg-slate-50 h-32"></div>
      </div>

      {/* Detail Block Skeleton */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="md:col-span-2 border border-slate-200 rounded-md p-6 bg-slate-50 h-64"></div>
        <div className="border border-slate-200 rounded-md p-6 bg-slate-50 h-64"></div>
      </div>
    </div>
  );
}
