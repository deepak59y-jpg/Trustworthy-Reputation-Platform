import math

import numpy as np
import pytest

from app.math_engine import (
    compute_eigen_trust,
    validate_and_normalize_matrix,
    calculate_delivery_velocity,
    calculate_ghosting_penalty,
    normalize_trust_score,
    calculate_composite_score,
    GHOSTING_PENALTY_CAP,
    GHOSTING_DECAY_TAU_SECONDS,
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


def test_ghosting_penalty_no_silence():
    """No elapsed silent time (or negative, i.e. not yet overdue) means no penalty."""
    assert calculate_ghosting_penalty(0) == 0.0
    assert calculate_ghosting_penalty(-100) == 0.0


def test_ghosting_penalty_saturates_at_cap():
    """
    Exponential decay curve: penalty should grow monotonically with elapsed silent
    time and asymptotically approach (but never reach or exceed) the cap.
    """
    short_silence = calculate_ghosting_penalty(3600)          # 1 hour
    one_tau = calculate_ghosting_penalty(GHOSTING_DECAY_TAU_SECONDS)  # 7 days
    long_silence = calculate_ghosting_penalty(GHOSTING_DECAY_TAU_SECONDS * 10)  # 70 days

    assert 0.0 < short_silence < one_tau < long_silence < GHOSTING_PENALTY_CAP
    # At exactly one time-constant, penalty should be cap * (1 - e^-1) ~= 0.316 for cap=0.5
    assert math.isclose(one_tau, GHOSTING_PENALTY_CAP * (1 - math.exp(-1)), rel_tol=1e-9)
    # Never exceeds the cap even for very long silences (float64 underflow means the
    # curve can only get so close before rounding to exactly the cap)
    assert calculate_ghosting_penalty(GHOSTING_DECAY_TAU_SECONDS * 1000) <= GHOSTING_PENALTY_CAP


def test_normalize_trust_score():
    # EigenTrust scores sum to 1.0 across n users; multiplying by n gives a
    # "relative to uniform baseline" scale where 1.0 == average trust.
    assert normalize_trust_score(1 / 5, 5) == pytest.approx(1.0)
    assert normalize_trust_score(0.5, 5) == pytest.approx(2.5)
    assert normalize_trust_score(0.1, 0) == 0.0


def test_composite_score_known_inputs():
    # Average trust, perfect delivery velocity, no ghosting -> S_u = 0.7*1.0 + 0.3*1.0 - 0 = 1.0
    assert calculate_composite_score(trust_component=1.0, delivery_velocity=1.0, ghosting_penalty=0.0) == pytest.approx(1.0)

    # Average trust, zero delivery velocity, no ghosting -> S_u = 0.7
    assert calculate_composite_score(trust_component=1.0, delivery_velocity=0.0, ghosting_penalty=0.0) == pytest.approx(0.7)

    # Ghosting penalty subtracts directly from the blended score
    assert calculate_composite_score(
        trust_component=1.0, delivery_velocity=1.0, ghosting_penalty=0.4
    ) == pytest.approx(0.6)

    # Custom weights must still sum to 1.0
    assert calculate_composite_score(
        trust_component=2.0, delivery_velocity=0.5, ghosting_penalty=0.0, w1=0.5, w2=0.5
    ) == pytest.approx(1.25)


def test_composite_score_rejects_invalid_weights():
    with pytest.raises(ValueError):
        calculate_composite_score(trust_component=1.0, delivery_velocity=1.0, ghosting_penalty=0.0, w1=0.5, w2=0.6)
