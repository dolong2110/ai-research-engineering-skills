#!/usr/bin/env python3
"""Reusable 4-invariant ML pre-flight sanity verifier (shapes/finiteness, gradients, batch independence, 1-batch overfit)."""

from __future__ import annotations

import argparse
import math
import sys
from typing import Callable, List, Sequence, Tuple


def check_finite_and_shape(
    matrix: Sequence[Sequence[float]],
    expected_shape: Tuple[int, int],
) -> None:
    """Assert 2D batch output matches expected (B, D) shape and contains only finite floats."""
    b_exp, d_exp = expected_shape
    if len(matrix) != b_exp:
        raise AssertionError(f"Batch size mismatch: expected {b_exp}, got {len(matrix)}")
    for i, row in enumerate(matrix):
        if len(row) != d_exp:
            raise AssertionError(f"Feature dim mismatch at row {i}: expected {d_exp}, got {len(row)}")
        for j, v in enumerate(row):
            if not math.isfinite(v):
                raise AssertionError(f"Non-finite output at ({i}, {j}): {v}")


def check_gradient_flow(
    loss_fn: Callable[[List[float]], float],
    grad_fn: Callable[[List[float]], List[float]],
    params: Sequence[float],
    eps: float = 1e-6,
    atol: float = 1e-4,
) -> float:
    """Verify analytical gradients are finite, non-zero, and match central finite differences."""
    w = list(params)
    grad = grad_fn(w)
    if len(grad) != len(w):
        raise AssertionError("Gradient length does not match parameter length.")
    if any(not math.isfinite(g) for g in grad):
        raise AssertionError("Non-finite gradient detected.")
    if sum(abs(g) for g in grad) == 0.0:
        raise AssertionError("All-zero gradient detected — graph may be detached.")

    max_err = 0.0
    for i in range(len(w)):
        w_pos = list(w)
        w_neg = list(w)
        w_pos[i] += eps
        w_neg[i] -= eps
        num_g = (loss_fn(w_pos) - loss_fn(w_neg)) / (2.0 * eps)
        err = abs(grad[i] - num_g)
        max_err = max(max_err, err)
        if err > atol:
            raise AssertionError(f"Grad mismatch at param {i}: analytical={grad[i]:.6g}, numerical={num_g:.6g}")
    return max_err


def check_batch_independence(
    forward_fn: Callable[[List[List[float]]], List[List[float]]],
    batch: Sequence[Sequence[float]],
    tol: float = 1e-9,
) -> float:
    """Modify sample 1 while keeping sample 0 fixed; assert sample 0's output does not change."""
    if len(batch) < 2:
        raise ValueError("Batch independence check requires batch size >= 2.")
    b1 = [list(row) for row in batch]
    b2 = [list(row) for row in batch]
    b2[1] = [v * 3.5 + 7.25 for v in b2[1]]

    out1 = forward_fn(b1)
    out2 = forward_fn(b2)
    max_diff = max(abs(a - b) for a, b in zip(out1[0], out2[0]))
    if max_diff > tol:
        raise AssertionError(f"Cross-batch contamination detected: sample 0 shifted by {max_diff:.3e}!")
    return max_diff


def check_single_batch_overfit(
    step_fn: Callable[[], float],
    steps: int = 80,
    target_ratio: float = 0.05,
) -> Tuple[float, float]:
    """Run SGD steps on one fixed micro-batch and assert loss drops below target_ratio * init_loss."""
    init_loss = step_fn()
    last_loss = init_loss
    for _ in range(steps - 1):
        last_loss = step_fn()
        if not math.isfinite(last_loss):
            raise AssertionError("Training diverged to NaN/Inf during single-batch overfit check.")
    if last_loss > init_loss * target_ratio:
        raise AssertionError(
            f"Model failed to overfit single batch: init={init_loss:.4f}, final={last_loss:.4f} (target <= {init_loss * target_ratio:.4f})"
        )
    return init_loss, last_loss


def run_self_test() -> int:
    """Verify all 4 ML pre-flight invariants on a pure-Python 2-sample linear regressor."""
    xs = [[1.0, -0.5], [-0.8, 1.2]]
    ys = [1.5, -0.9]
    weights = [0.1, -0.2, 0.0]  # w0, w1, bias

    def forward(batch: List[List[float]], w: Sequence[float] = weights) -> List[List[float]]:
        return [[row[0] * w[0] + row[1] * w[1] + w[2]] for row in batch]

    def loss_fn(w: List[float]) -> float:
        preds = forward(xs, w)
        return sum((preds[i][0] - ys[i]) ** 2 for i in range(len(xs))) / len(xs)

    def grad_fn(w: List[float]) -> List[float]:
        preds = forward(xs, w)
        g = [0.0, 0.0, 0.0]
        n = len(xs)
        for i in range(n):
            diff = 2.0 * (preds[i][0] - ys[i]) / n
            g[0] += diff * xs[i][0]
            g[1] += diff * xs[i][1]
            g[2] += diff
        return g

    # 1. Shape & finiteness
    out = forward(xs)
    check_finite_and_shape(out, (2, 1))

    # 2. Gradient flow & numerical match
    max_grad_err = check_gradient_flow(loss_fn, grad_fn, weights)

    # 3. Batch independence (and confirm a leaky forward IS caught)
    shift = check_batch_independence(forward, xs)
    assert shift == 0.0
    leaky_caught = False
    try:
        def leaky_forward(batch: List[List[float]]) -> List[List[float]]:
            mean_x = sum(r[0] for r in batch) / len(batch)
            return [[r[0] + mean_x] for r in batch]
        check_batch_independence(leaky_forward, xs)
    except AssertionError:
        leaky_caught = True
    assert leaky_caught, "Expected batch-independence check to catch cross-batch mixing."

    # 4. Single-batch overfit
    w_train = list(weights)

    def train_step() -> float:
        cur_loss = loss_fn(w_train)
        g = grad_fn(w_train)
        lr = 0.2
        for i in range(len(w_train)):
            w_train[i] -= lr * g[i]
        return cur_loss

    init_l, final_l = check_single_batch_overfit(train_step, steps=80, target_ratio=0.01)
    print(
        f"[OK] ml_sanity_checks.py self-test passed (4/4 invariants: shape, grad_err={max_grad_err:.2e}, batch_indep, overfit {init_l:.3f}->{final_l:.4f})."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="4-invariant ML pre-flight sanity verifier.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in 4-invariant self-test.")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
