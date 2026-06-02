import React from "react";
import Link from "next/link";

export default function LandingPage() {
  return (
    <div className="max-w-4xl mx-auto px-6 py-20 flex-1 flex flex-col justify-center">
      <div className="space-y-6">
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full border border-slate-200 bg-slate-50 text-xs font-mono text-slate-600">
          <span>PROJECT STAGE: PHASE 1 math & data core</span>
        </div>
        
        <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-slate-900 leading-none">
          Professional Reputation, Calculated Transitively.
        </h1>
        
        <p className="text-lg text-slate-600 max-w-2xl leading-relaxed">
          TrustGraph maps authentic human reliability and professionalism by replacing flat stars and unverified reviews with a Sybil-resistant graph ranking algorithm. Establish portable credibility through milestone execution.
        </p>

        <div className="pt-4 flex flex-col sm:flex-row gap-4">
          <Link
            href="/dashboard"
            className="inline-flex items-center justify-center font-semibold bg-slate-800 text-white hover:bg-slate-700 px-6 py-3 rounded-md transition-all duration-150 ease-in-out text-base shadow-sm"
          >
            Access Developer Console
          </Link>
          <Link
            href="/profiles/76da89fe-832d-4112-a894-27489bb289cf"
            className="inline-flex items-center justify-center font-medium border border-slate-200 hover:bg-slate-50 px-6 py-3 rounded-md transition-all duration-150 ease-in-out text-slate-700 text-base"
          >
            View Demo Profile
          </Link>
        </div>
      </div>

      <div className="mt-20 grid grid-cols-1 sm:grid-cols-3 gap-8 border-t border-slate-100 pt-10">
        <div>
          <span className="font-mono text-xs text-slate-400 block mb-2">01 / REPUTATION ENGINE</span>
          <h3 className="font-bold text-slate-900 mb-1">Modified EigenTrust</h3>
          <p className="text-sm text-slate-600 leading-relaxed">
            Reputation propagates transitively through peer endorsements, protecting profiles from cluster-based Sybil attacks.
          </p>
        </div>
        <div>
          <span className="font-mono text-xs text-slate-400 block mb-2">02 / TRANSACTION INTEGRITY</span>
          <h3 className="font-bold text-slate-900 mb-1">Milestone Verification</h3>
          <p className="text-sm text-slate-600 leading-relaxed">
            Objective performance variables track contract deadliness, delivery velocity, and dispute frequencies directly.
          </p>
        </div>
        <div>
          <span className="font-mono text-xs text-slate-400 block mb-2">03 / ADOPTION UTILITY</span>
          <h3 className="font-bold text-slate-900 mb-1">Portable Trust Badges</h3>
          <p className="text-sm text-slate-600 leading-relaxed">
            Export scores dynamically via secure sandboxed iframe badges directly to resumes or GitHub portfolios.
          </p>
        </div>
      </div>
    </div>
  );
}
