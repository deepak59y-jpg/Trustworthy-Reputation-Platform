"use server";

import { getServerSession } from "next-auth";
import { revalidatePath } from "next/cache";

import { authOptions } from "@/lib/auth";
import { BACKEND_URL, internalAuthHeaders } from "@/lib/backend";
import type { Milestone, MilestoneStatus } from "@/lib/types";

export type ActionResult = { ok: boolean; error?: string };

async function requireSessionUserId(): Promise<string> {
  const session = await getServerSession(authOptions);
  const userId = session?.user?.id;
  if (!userId) {
    throw new Error("Not authenticated.");
  }
  return userId;
}

function revalidateMilestoneViews(milestone: Milestone) {
  revalidatePath("/dashboard");
  revalidatePath("/dashboard/milestones");
  revalidatePath(`/profiles/${milestone.client_id}`);
  revalidatePath(`/profiles/${milestone.provider_id}`);
}

export async function createMilestoneAction(
  _prevState: ActionResult,
  formData: FormData
): Promise<ActionResult> {
  const actorId = await requireSessionUserId();

  const counterpartId = String(formData.get("counterpartId") ?? "").trim();
  const title = String(formData.get("title") ?? "").trim();
  const deadlineLocal = String(formData.get("deadline") ?? "");
  const actorRole = String(formData.get("actorRole") ?? "Provider");

  if (!counterpartId || !title || !deadlineLocal) {
    return { ok: false, error: "All fields are required." };
  }
  if (counterpartId === actorId) {
    return { ok: false, error: "Counterpart must be a different user." };
  }

  const deadlineDate = new Date(deadlineLocal);
  if (Number.isNaN(deadlineDate.getTime())) {
    return { ok: false, error: "Invalid deadline." };
  }

  const clientId = actorRole === "Client" ? actorId : counterpartId;
  const providerId = actorRole === "Provider" ? actorId : counterpartId;

  const res = await fetch(`${BACKEND_URL}/api/v1/milestones`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...internalAuthHeaders(actorId),
    },
    body: JSON.stringify({
      client_id: clientId,
      provider_id: providerId,
      title,
      deadline: deadlineDate.toISOString(),
    }),
    cache: "no-store",
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    return { ok: false, error: body.detail ?? "Failed to create milestone." };
  }

  const milestone: Milestone = await res.json();
  revalidateMilestoneViews(milestone);
  return { ok: true };
}

export async function updateMilestoneStatusAction(
  milestoneId: string,
  newStatus: MilestoneStatus
): Promise<ActionResult> {
  const actorId = await requireSessionUserId();

  const res = await fetch(`${BACKEND_URL}/api/v1/milestones/${milestoneId}/status`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      ...internalAuthHeaders(actorId),
    },
    body: JSON.stringify({ new_status: newStatus }),
    cache: "no-store",
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    return { ok: false, error: body.detail ?? "Failed to update milestone." };
  }

  const milestone: Milestone = await res.json();
  revalidateMilestoneViews(milestone);
  return { ok: true };
}
