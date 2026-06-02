import numpy as np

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
