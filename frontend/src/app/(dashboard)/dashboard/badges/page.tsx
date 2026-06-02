import React from "react";

export default function BadgesPage() {
  const defaultUser = "76da89fe-832d-4112-a894-27489bb289cf";

  return (
    <div className="p-8 max-w-6xl mx-auto w-full">
      <div className="mb-8">
        <span className="font-mono text-xs text-slate-400">CREDIBILITY SYNDICATION</span>
        <h1 className="text-2xl font-bold text-slate-900 mt-1 font-mono tracking-tight">
          Trust Badge Generator
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Export and embed your validated EigenTrust reputation score on external portfolios, resumes, and GitHub READMEs.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Configurations Box */}
        <div className="md:col-span-1 border border-slate-200 rounded-md p-6 bg-white flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-900 uppercase font-mono tracking-tight mb-4 border-b border-slate-100 pb-2">
              Configurations
            </h3>
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-mono text-slate-500 uppercase mb-1">
                  Format Type
                </label>
                <select className="w-full bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 font-mono text-xs text-slate-700">
                  <option>Standard Sandboxed HTML (Iframe)</option>
                  <option>Dynamic SVG Badge</option>
                  <option>Markdown badge link</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-mono text-slate-500 uppercase mb-1">
                  Color Theme
                </label>
                <select className="w-full bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 font-mono text-xs text-slate-700">
                  <option>Slate Classic (Neutral Light)</option>
                  <option>Off-White Slate (Muted Minimal)</option>
                </select>
              </div>
            </div>
          </div>

          <div className="pt-6 border-t border-slate-100 mt-6">
            <span className="text-[10px] font-mono text-slate-400 block uppercase">
              SANDBOX SECURITY PROTOCOL
            </span>
            <p className="text-[10px] text-slate-400 mt-1 leading-relaxed">
              Embeds run isolated under standard iframe policies preventing session leakage or site tracking.
            </p>
          </div>
        </div>

        {/* Preview & Code Block */}
        <div className="md:col-span-2 space-y-6">
          {/* Preview Container */}
          <div className="border border-slate-200 rounded-md p-6 bg-white">
            <h3 className="text-sm font-bold text-slate-900 uppercase font-mono tracking-tight mb-4 border-b border-slate-100 pb-2">
              Live Badge Preview
            </h3>
            <div className="py-8 bg-slate-50 rounded-md border border-slate-100 flex items-center justify-center">
              {/* Trust Badge Element */}
              <div className="w-[280px] h-[90px] border border-slate-200 bg-white rounded p-4 flex flex-col justify-between font-mono">
                <div className="flex justify-between items-start">
                  <div>
                    <span className="text-[9px] text-slate-400 block uppercase tracking-tight">TRUSTGRAPH VERIFIED</span>
                    <span className="text-xs font-bold text-slate-800">user_76da89</span>
                  </div>
                  <span className="text-xs bg-slate-100 text-slate-800 px-1.5 py-0.5 rounded font-bold text-[9px]">
                    PHASE 1
                  </span>
                </div>
                <div className="flex justify-between items-baseline">
                  <span className="text-[9px] text-slate-400 uppercase">SCORE</span>
                  <span className="text-xl font-extrabold tracking-tight text-slate-900">
                    0.08421
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Embed Code Container */}
          <div className="border border-slate-200 rounded-md p-6 bg-white">
            <h3 className="text-sm font-bold text-slate-900 uppercase font-mono tracking-tight mb-4 border-b border-slate-100 pb-2">
              Syndication Code
            </h3>
            <span className="text-[10px] font-mono text-slate-400 block uppercase">
              HTML IFRAME STRUCTURE
            </span>
            <code className="text-xs block mt-2 p-3 bg-slate-50 border border-slate-100 rounded text-slate-600 select-all overflow-x-auto whitespace-pre font-mono">
              {`<iframe 
  src="http://localhost:3000/badges/${defaultUser}" 
  width="280" 
  height="90" 
  frameborder="0" 
  scrolling="no">
</iframe>`}
            </code>
          </div>
        </div>
      </div>
    </div>
  );
}
