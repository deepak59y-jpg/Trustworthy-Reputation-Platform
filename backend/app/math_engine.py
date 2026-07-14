import math

import numpy as np

# Ghosting penalty decay constants.
# Exponential (not linear) decay: harm from unresponsiveness accrues quickly once a
# provider goes silent past a deadline, then saturates at GHOSTING_PENALTY_CAP rather
# than growing unbounded - a single very-overdue milestone shouldn't be able to drive
# the composite score to an arbitrarily large negative number. A linear ramp would
# either be too lenient early on or have to be clipped anyway, so exponential-to-cap
# models the "trust erodes fast, then the account is just marked untrustworthy" shape
# more naturally.
GHOSTING_PENALTY_CAP = 0.5
GHOSTING_DECAY_TAU_SECONDS = 7 * 24 * 3600.0  # 7-day time constant

# Composite score default weights (must sum to 1.0).
DEFAULT_TRUST_WEIGHT = 0.7   # w1
DEFAULT_VELOCITY_WEIGHT = 0.3  # w2

def validate_and_normalize_matrix(matrix_c: np.ndarray, pre_trust_p: np.ndarray) -> np.ndarray:
    """
    Validates that the transition matrix C is row-normalized.
    For rows summing to 0 (sink nodes), falls back to the pre_trust_p vector.
    For rows with rounding anomalies, performs row normalization.
    """
    n = matrix_c.shape[0]
    c_clean = np.copy(matrix_c).astype(float)
    
    # Ensure pre_trust_p is a column vector of shape (n, 1)
    if pre_trust_p.ndim == 1:
        p_vector = pre_trust_p
    else:
        p_vector = pre_trust_p.reshape(-1)
        
    if len(p_vector) != n:
        raise ValueError(f"Shape mismatch: pre_trust_p size {len(p_vector)} does not match matrix size {n}")
        
    # Check/normalize pre_trust_p vector sum
    p_sum = np.sum(p_vector)
    if not np.isclose(p_sum, 1.0, atol=1e-9):
        if p_sum > 0:
            p_vector = p_vector / p_sum
        else:
            p_vector = np.ones(n) / n
            
    for i in range(n):
        row_sum = np.sum(c_clean[i])
        if np.isclose(row_sum, 0.0, atol=1e-9):
            # Sink node fallback to pre_trust_p
            c_clean[i] = p_vector
        elif not np.isclose(row_sum, 1.0, atol=1e-9):
            # Anomaly trapped: perform fallback row normalization
            c_clean[i] = c_clean[i] / row_sum
            
    return c_clean

def compute_eigen_trust(matrix_c: np.ndarray, pre_trust_p: np.ndarray, alpha: float = 0.15, epsilon: float = 1e-5, max_iter: int = 100) -> np.ndarray:
    """
    matrix_c: Row-normalized local trust matrix (N x N)
    pre_trust_p: Uniform distribution baseline anchor vector (N x 1)
    alpha: Teleportation coefficient to handle isolated sub-graphs
    """
    n = matrix_c.shape[0]
    if n == 0:
        return np.array([])
        
    # Ensure matrix C is properly row-normalized
    c_normalized = validate_and_normalize_matrix(matrix_c, pre_trust_p)
    
    # Convert vectors to shapes (N, 1) for matrix operations
    t = np.copy(pre_trust_p).astype(float).reshape(n, 1)
    p = np.copy(pre_trust_p).astype(float).reshape(n, 1)
    
    for i in range(max_iter):
        t_next = (1 - alpha) * np.dot(c_normalized.T, t) + alpha * p
        # Check convergence matrix metrics using L1 norm
        if np.linalg.norm(t_next - t, ord=1) < epsilon:
            return t_next
        t = t_next
    return t

def calculate_delivery_velocity(completed_milestones: int, on_time_milestones: int) -> float:
    """
    Calculates delivery velocity as the ratio of on-time milestones to completed milestones.
    Traps zero-division under cold-start conditions (completed_milestones == 0) returning 0.0.
    """
    if completed_milestones <= 0:
        return 0.0
    return float(on_time_milestones) / completed_milestones


def calculate_ghosting_penalty(
    silent_seconds: float,
    cap: float = GHOSTING_PENALTY_CAP,
    tau_seconds: float = GHOSTING_DECAY_TAU_SECONDS,
) -> float:
    """
    Time-decay ghosting penalty: delta(t_silent) = cap * (1 - e^(-t_silent / tau)).

    t_silent is the elapsed time (seconds) a user has gone unresponsive past the
    deadline of a still-Active milestone they committed to. Exponential curve chosen
    over linear so the penalty ramps up quickly but saturates at `cap` (see module
    docstring comment above `GHOSTING_PENALTY_CAP`).
    """
    if silent_seconds <= 0:
        return 0.0
    return cap * (1 - math.exp(-silent_seconds / tau_seconds))


def normalize_trust_score(raw_trust_score: float, n_users: int) -> float:
    """
    EigenTrust output is a probability distribution over n_users (sums to 1.0), so a
    single user's raw score shrinks as the network grows and isn't on a comparable
    scale to a 0..1 ratio like delivery velocity. Multiplying by n_users rescales it
    to "trust relative to a uniform baseline" (1.0 == average trust), which is the
    conventional normalization used when blending EigenTrust with other 0..1 signals.
    """
    if n_users <= 0:
        return 0.0
    return raw_trust_score * n_users


def calculate_composite_score(
    trust_component: float,
    delivery_velocity: float,
    ghosting_penalty: float,
    w1: float = DEFAULT_TRUST_WEIGHT,
    w2: float = DEFAULT_VELOCITY_WEIGHT,
) -> float:
    """
    S_u = w1 * t_u + w2 * V_u - delta(t_silent)

    trust_component: normalized EigenTrust score (see normalize_trust_score).
    delivery_velocity: on-time submissions / total contracts, in [0, 1].
    ghosting_penalty: output of calculate_ghosting_penalty.
    w1 + w2 must sum to 1.0.
    """
    if not math.isclose(w1 + w2, 1.0, abs_tol=1e-9):
        raise ValueError(f"w1 + w2 must sum to 1.0, got {w1 + w2}")
    return (w1 * trust_component) + (w2 * delivery_velocity) - ghosting_penalty
