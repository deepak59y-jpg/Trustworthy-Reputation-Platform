import numpy as np
import pytest

from app.math_engine import (
    compute_eigen_trust,
    validate_and_normalize_matrix,
    calculate_delivery_velocity
)

def test_standard_convergence():
    """
    Verifies that the EigenTrust score vector converges correctly for a simple graph.
    User 0 endorses User 1, User 1 endorses User 2, User 2 endorses User 0.
    """
    matrix_c = np.array([
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
        [1.0, 0.0, 0.0]
    ])
    pre_trust_p = np.array([1/3, 1/3, 1/3])
    
    trust_vector = compute_eigen_trust(matrix_c, pre_trust_p, alpha=0.15)
    
    assert trust_vector.shape == (3, 1)
    # The graph is symmetrical, so all scores should converge to equal values (1/3)
    assert np.allclose(trust_vector, 1/3, atol=1e-3)

def test_sink_nodes():
    """
    Tests sink handling. If a node (e.g. node 2) has no outgoing endorsements,
    it should fall back to pre-trust vector p.
    """
    matrix_c = np.array([
        [0.0, 1.0, 0.0],
        [1.0, 0.0, 0.0],
        [0.0, 0.0, 0.0]  # Sink node
    ])
    pre_trust_p = np.array([0.4, 0.4, 0.2])
    
    # validate_and_normalize_matrix should replace row 2 with pre_trust_p
    normalized_c = validate_and_normalize_matrix(matrix_c, pre_trust_p)
    assert np.allclose(normalized_c[2], [0.4, 0.4, 0.2])
    
    # Run convergence
    trust_vector = compute_eigen_trust(matrix_c, pre_trust_p, alpha=0.1)
    assert trust_vector.shape == (3, 1)
    assert np.isclose(np.sum(trust_vector), 1.0, atol=1e-5)

def test_row_sum_normalization_anomaly():
    """
    Tests anomaly handling when a row doesn't sum to 1.0 or 0.0 (e.g. rounding errors like 0.85).
    It should perform row-wise normalization.
    """
    matrix_c = np.array([
        [0.5, 0.5, 0.0],
        [0.0, 0.8, 0.0], # sums to 0.8 (anomaly)
        [0.0, 0.0, 1.2]  # sums to 1.2 (anomaly)
    ])
    pre_trust_p = np.ones(3) / 3
    
    normalized_c = validate_and_normalize_matrix(matrix_c, pre_trust_p)
    
    assert np.isclose(np.sum(normalized_c[0]), 1.0)
    assert np.isclose(np.sum(normalized_c[1]), 1.0)
    assert np.isclose(np.sum(normalized_c[2]), 1.0)
    
    # Row 1 should be normalized to [0, 1, 0]
    assert np.allclose(normalized_c[1], [0.0, 1.0, 0.0])
    # Row 2 should be normalized to [0, 0, 1]
    assert np.allclose(normalized_c[2], [0.0, 0.0, 1.0])

def test_delivery_velocity_calculation():
    """
    Tests delivery velocity calculation, ensuring zero-division checks.
    """
    # Cold-start scenario
    assert calculate_delivery_velocity(0, 0) == 0.0
    assert calculate_delivery_velocity(-1, 0) == 0.0
    
    # Standard scenarios
    assert calculate_delivery_velocity(10, 8) == 0.8
    assert calculate_delivery_velocity(5, 5) == 1.0
    assert calculate_delivery_velocity(3, 0) == 0.0
