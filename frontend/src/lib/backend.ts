// Server-side only module (imported from Server Components / Server Actions /
// Route Handlers only - never from a "use client" component). Base URL for
// reaching the FastAPI backend. Inside docker-compose this resolves to the
// `backend` service DNS name; for local `npm run dev` (outside Docker) it
// falls back to localhost.
export const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";

const INTERNAL_API_KEY = process.env.INTERNAL_API_KEY ?? "local-dev-internal-key";

/**
 * Headers proving a write request comes from our own authenticated frontend
 * server, not the browser directly. `userId` must be the id from a verified
 * NextAuth session - never a value taken from client input.
 */
export function internalAuthHeaders(userId: string): Record<string, string> {
  return {
    "X-Internal-Key": INTERNAL_API_KEY,
    "X-User-Id": userId,
  };
}
