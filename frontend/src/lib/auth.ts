import type { NextAuthOptions } from "next-auth";
import CredentialsProvider from "next-auth/providers/credentials";

import { BACKEND_URL } from "@/lib/backend";
import type { AuthUserResponse } from "@/lib/types";

export const authOptions: NextAuthOptions = {
  providers: [
    CredentialsProvider({
      name: "TrustGraph Credentials",
      credentials: {
        username: { label: "Username", type: "text" },
        password: { label: "Password", type: "password" },
      },
      async authorize(credentials) {
        if (!credentials?.username || !credentials?.password) {
          return null;
        }

        const res = await fetch(`${BACKEND_URL}/api/v1/auth/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            username: credentials.username,
            password: credentials.password,
          }),
          cache: "no-store",
        });

        if (!res.ok) {
          return null;
        }

        const user: AuthUserResponse = await res.json();
        return { id: user.id, name: user.username };
      },
    }),
  ],
  session: {
    // Encrypted cookie session signed with NEXTAUTH_SECRET - no separate
    // session store needed for this demo.
    strategy: "jwt",
  },
  pages: {
    signIn: "/auth/signin",
  },
  callbacks: {
    async jwt({ token, user }) {
      if (user) {
        token.sub = user.id;
        token.name = user.name;
      }
      return token;
    },
    async session({ session, token }) {
      if (session.user && token.sub) {
        const userWithId = session.user as { id?: string };
        userWithId.id = token.sub;
        session.user.name = (token.name as string | null) ?? session.user.name;
      }
      return session;
    },
  },
};
