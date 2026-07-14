"use client";

import { signOut } from "next-auth/react";

export function SignOutButton() {
  return (
    <button
      onClick={() => signOut({ callbackUrl: "/" })}
      className="text-[10px] font-mono text-slate-500 hover:text-slate-800 transition-all duration-150 ease-in-out underline mt-1 text-left"
    >
      Disconnect Node
    </button>
  );
}
