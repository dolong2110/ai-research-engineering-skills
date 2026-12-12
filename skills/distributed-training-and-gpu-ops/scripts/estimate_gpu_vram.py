#!/usr/bin/env python3
"""Estimate per-GPU VRAM requirements for Transformer training (DDP / ZeRO / FSDP / LoRA)."""

import argparse
import sys


def estimate_vram_gib(
    params_b: float,
    trainable_frac: float = 1.0,
    precision_bytes: float = 2.0,
    optimizer: str = "adamw",
    batch_size: int = 1,
    seq_len: int = 2048,
    hidden_size: int = 4096,
    num_layers: int = 32,
    num_gpus: int = 1,
    zero_stage: int = 0,
    grad_checkpointing: bool = False,
) -> tuple[float, float, float, float, float]:
    total_params = params_b * 1e9
    trainable_params = total_params * max(0.0, min(1.0, trainable_frac))
    gpus = max(1, num_gpus)
    gib = 1024 ** 3

    weight_bytes = total_params * precision_bytes
    if zero_stage == 3:
        weight_bytes /= gpus

    grad_bytes = trainable_params * (4.0 if precision_bytes >= 4.0 else 2.0)
    if zero_stage >= 2:
        grad_bytes /= gpus

    if optimizer == "adamw":
        opt_bytes_per_param = 12.0 if precision_bytes < 4.0 else 8.0
    elif optimizer == "adamw8bit":
        opt_bytes_per_param = 6.0 if precision_bytes < 4.0 else 2.0
    else:
        opt_bytes_per_param = 4.0

    opt_bytes = trainable_params * opt_bytes_per_param
    if zero_stage >= 1:
        opt_bytes /= gpus

    act_factor = 2.0 if grad_checkpointing else 10.0
    act_bytes = act_factor * batch_size * seq_len * hidden_size * num_layers * 2.0

    subtotal_gib = (weight_bytes + grad_bytes + opt_bytes + act_bytes) / gib
    total_gib = subtotal_gib * 1.10 + 1.5
    return weight_bytes / gib, grad_bytes / gib, opt_bytes / gib, act_bytes / gib, total_gib


def run_self_test() -> int:
    _, _, _, _, full_7b = estimate_vram_gib(7.0, trainable_frac=1.0, zero_stage=0)
    _, _, _, _, zero3_7b = estimate_vram_gib(7.0, trainable_frac=1.0, num_gpus=8, zero_stage=3, grad_checkpointing=True)
    _, _, _, _, qlora_7b = estimate_vram_gib(7.0, trainable_frac=0.01, precision_bytes=0.5, grad_checkpointing=True)
    assert full_7b > 100.0
    assert zero3_7b < full_7b / 4.0
    assert qlora_7b < 24.0
    print(f"[OK] estimate_gpu_vram.py self-test passed (7B full={full_7b:.1f} GiB, 8xZeRO-3={zero3_7b:.1f} GiB, QLoRA={qlora_7b:.1f} GiB).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Estimate per-GPU VRAM for Transformer training.")
    parser.add_argument("--params-b", type=float, default=None, help="Total model parameters in billions (e.g. 7 for 7B).")
    parser.add_argument("--trainable-frac", type=float, default=1.0, help="Fraction of trainable params (1.0=full FT, ~0.01=LoRA).")
    parser.add_argument("--precision-bytes", type=float, default=2.0, help="Weight bytes per param (2.0=bf16/fp16, 0.5=4bit QLoRA, 4.0=fp32).")
    parser.add_argument("--optimizer", choices=["adamw", "adamw8bit", "sgd"], default="adamw")
    parser.add_argument("--batch-size", type=int, default=1, help="Micro-batch size per GPU.")
    parser.add_argument("--seq-len", type=int, default=2048, help="Sequence length.")
    parser.add_argument("--hidden-size", type=int, default=4096, help="Model hidden dimension d_model.")
    parser.add_argument("--num-layers", type=int, default=32, help="Number of transformer layers.")
    parser.add_argument("--num-gpus", type=int, default=1, help="Number of GPUs in data/FSDP shard group.")
    parser.add_argument("--zero-stage", type=int, choices=[0, 1, 2, 3], default=0, help="0=DDP, 1=ZeRO-1, 2=ZeRO-2, 3=FSDP/ZeRO-3.")
    parser.add_argument("--grad-checkpointing", action="store_true", help="Enable activation checkpointing.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in VRAM sizing sanity tests.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if args.params_b is None:
        parser.error("--params-b is required unless --self-test is set.")

    w_gib, g_gib, o_gib, a_gib, total_gib = estimate_vram_gib(
        params_b=args.params_b,
        trainable_frac=args.trainable_frac,
        precision_bytes=args.precision_bytes,
        optimizer=args.optimizer,
        batch_size=args.batch_size,
        seq_len=args.seq_len,
        hidden_size=args.hidden_size,
        num_layers=args.num_layers,
        num_gpus=args.num_gpus,
        zero_stage=args.zero_stage,
        grad_checkpointing=args.grad_checkpointing,
    )

    print("=== Per-GPU VRAM Estimate ===")
    print(f"Config          : {args.params_b:g}B params (trainable={args.trainable_frac*100:.1f}%), {args.num_gpus} GPU(s), ZeRO/FSDP Stage {args.zero_stage}, grad_ckpt={args.grad_checkpointing}")
    print(f"Weights         : {w_gib:6.2f} GiB")
    print(f"Gradients       : {g_gib:6.2f} GiB")
    print(f"Optimizer ({args.optimizer:<8}): {o_gib:6.2f} GiB")
    print(f"Activations     : {a_gib:6.2f} GiB (micro-batch={args.batch_size}, seq={args.seq_len})")
    print(f"Est. Total Peak : {total_gib:6.2f} GiB (includes ~10% allocator fragmentation + CUDA context)")

    tiers = [(24, "RTX 4090 / A10G / L4"), (40, "A100-40GB"), (48, "L40S / A6000"), (80, "A100/H100-80GB"), (141, "H200-141GB")]
    fit = next((name for cap, name in tiers if total_gib <= cap * 0.95), "Requires multi-node FSDP/TP or lower micro-batch")
    print(f"Minimum GPU Fit : {fit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
