import NextAuth from "next-auth";
import CredentialsProvider from "next-auth/providers/credentials";

const handler = NextAuth({
  providers: [
    CredentialsProvider({
      name: "Mock Identity Credentials",
      credentials: {
        username: { label: "Username", type: "text" },
        password: { label: "Password", type: "password" },
      },
      async authorize(credentials) {
        if (credentials?.username) {
          return {
            id: "76da89fe-832d-4112-a894-27489bb289cf",
            name: credentials.username,
            email: `${credentials.username}@trustgraph.local`,
          };
        }
        return null;
      },
    }),
  ],
  pages: {
    signIn: "/auth/signin",
  },
  callbacks: {
    async session({ session, token }) {
      if (session.user && token.sub) {
        const userWithId = session.user as { id?: string };
        userWithId.id = token.sub;
      }
      return session;
    },
  },
});

export { handler as GET, handler as POST };
