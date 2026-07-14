export interface EndorsementCreatePayload {
  source_user_id: string; // UUID v4
  target_user_id: string; // UUID v4
  stake_weight: number;   // range [0.0, 1.0]
}

export interface MilestoneCreatePayload {
  client_id: string;      // UUID v4
  provider_id: string;    // UUID v4
  title: string;          // min_length=3, max_length=120
  deadline: string;       // ISO 8601 UTC string
}

export type MilestoneStatus =
  | "Proposed"
  | "Active"
  | "Delivered"
  | "Missed"
  | "Disputed";

export interface MilestoneUpdateStatusPayload {
  new_status: MilestoneStatus;
}

export interface Milestone {
  id: string;             // UUID v4
  title: string;
  deadline: string;       // ISO 8601 UTC string
  status: MilestoneStatus;
  client_id: string;
  provider_id: string;
  role: "Client" | "Provider" | null;
  submitted_at?: string | null; // ISO 8601 UTC string
  on_time?: boolean | null;
}

export interface ReputationMetrics {
  global_reputation_score: number;
  network_percentile: number;
  delivery_velocity: number;
  dispute_rate: number;
  composite_score: number;
  ghosting_penalty: number;
}

export interface ReputationResponse {
  user_id: string;
  metrics: ReputationMetrics;
  last_updated: string;   // ISO 8601 UTC string
}

export interface UserRegisterPayload {
  username: string; // min_length=3, max_length=40
  password: string; // min_length=8, max_length=200
}

export interface UserLoginPayload {
  username: string;
  password: string;
}

export interface AuthUserResponse {
  id: string;
  username: string;
}
