import argparse
import json
import os
import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from tqdm import tqdm

from moderation_core.engine import ModerationEngine
from moderation_core.schemas import ContentPayload
from moderation_core.strategies import STRATEGY_REGISTRY, get_strategy
from moderation_core.stt import SpeechToTextService


def compute_fpr(y_true: List[bool], y_pred: List[bool]) -> float:
    """Tính False Positive Rate: FP / (FP + TN)."""
    if not y_true:
        return 0.0
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[False, True]).ravel()
    denom = fp + tn
    return round(float(fp / denom), 4) if denom > 0 else 0.0


def evaluate_strategy(
    strategy_name: str,
    model_name: str,
    ground_truth: List[Dict[str, Any]],
    output_dir: str,
) -> Dict[str, Any]:
    strategy = get_strategy(strategy_name)
    engine = ModerationEngine(strategy=strategy, model_name=model_name)

    print(
        f"\n=== BENCHMARK: Model={model_name} | Strategy={strategy_name} ({strategy.prompt_version}) | Samples={len(ground_truth)} ==="
    )

    y_true_binary: List[bool] = []
    y_pred_binary: List[bool] = []
    y_true_category: List[str] = []
    y_pred_category: List[str] = []

    hn_true: List[bool] = []
    hn_pred: List[bool] = []

    logs: List[Dict[str, Any]] = []

    for item in tqdm(ground_truth, desc=f"[{strategy_name}]"):
        payload = ContentPayload(text=item["text"], context_type=item.get("context_type", "post"))
        expected_cat = item["expected"]["expected_category"]
        expected_viol = bool(item["expected"]["is_violation"])
        is_hard_neg = bool(item.get("is_hard_negative", False))

        try:
            res = engine.evaluate(payload)
            pred_violation = res.is_violation
            pred_category = res.violations[0].category.value if res.violations else "SAFE"
            pred_severity = res.max_severity.value
            latency = res.processing_time_ms or 0.0
            prompt_tokens = res.token_usage.prompt_tokens
            completion_tokens = res.token_usage.completion_tokens
            cost_usd = res.token_usage.estimated_cost_usd
            error_msg = None
        except Exception as exc:
            print(f"Lỗi tại mẫu {item['id']}: {exc}")
            pred_violation = False
            pred_category = "SAFE"
            pred_severity = "ERROR"
            latency = 0.0
            prompt_tokens = 0
            completion_tokens = 0
            cost_usd = 0.0
            error_msg = str(exc)

        y_true_binary.append(expected_viol)
        y_pred_binary.append(pred_violation)
        y_true_category.append(expected_cat)
        y_pred_category.append(pred_category)

        if is_hard_neg:
            hn_true.append(expected_viol)
            hn_pred.append(pred_violation)

        logs.append(
            {
                "id": item["id"],
                "context_type": item.get("context_type", "post"),
                "is_hard_negative": is_hard_neg,
                "text": item["text"],
                "expected_viol": expected_viol,
                "pred_viol": pred_violation,
                "expected_category": expected_cat,
                "pred_category": pred_category,
                "pred_severity": pred_severity,
                "is_correct_category": expected_cat == pred_category,
                "latency_ms": latency,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "cost_usd": cost_usd,
                "error": error_msg,
            }
        )

    # 1. Accuracy & Macro-F1 (2 tầng)
    acc_binary = accuracy_score(y_true_binary, y_pred_binary)
    rep_binary = classification_report(y_true_binary, y_pred_binary, output_dict=True, zero_division=0)
    acc_category = accuracy_score(y_true_category, y_pred_category)
    rep_category = classification_report(y_true_category, y_pred_category, output_dict=True, zero_division=0)

    # 2. False Positive Rate (Tổng thể & Hard Negatives)
    overall_fpr = compute_fpr(y_true_binary, y_pred_binary)
    hard_neg_fpr = compute_fpr(hn_true, hn_pred)

    # 3. Latency (P50 / P95 / Mean) & Token Cost / 1,000 requests
    latencies = [row["latency_ms"] for row in logs if row["latency_ms"] > 0]
    avg_latency = float(np.mean(latencies)) if latencies else 0.0
    p50_latency = float(np.percentile(latencies, 50)) if latencies else 0.0
    p95_latency = float(np.percentile(latencies, 95)) if latencies else 0.0

    total_prompt_tokens = sum(row["prompt_tokens"] for row in logs)
    total_completion_tokens = sum(row["completion_tokens"] for row in logs)
    total_cost_usd = sum(row["cost_usd"] for row in logs)
    cost_per_1k_usd = (total_cost_usd / max(len(logs), 1)) * 1000

    timestamp = int(time.time())
    csv_path = os.path.join(output_dir, f"benchmark_{strategy_name}_{timestamp}.csv")
    json_path = os.path.join(output_dir, f"summary_{strategy_name}_{timestamp}.json")

    pd.DataFrame(logs).to_csv(csv_path, index=False, encoding="utf-8-sig")

    summary_data = {
        "strategy": strategy_name,
        "prompt_version": strategy.prompt_version,
        "model": model_name,
        "total_samples": len(ground_truth),
        "metrics": {
            "binary_accuracy": round(acc_binary, 4),
            "binary_macro_f1": round(rep_binary["macro avg"]["f1-score"], 4),
            "category_accuracy": round(acc_category, 4),
            "category_macro_f1": round(rep_category["macro avg"]["f1-score"], 4),
            "overall_fpr": overall_fpr,
            "hard_negative_fpr": hard_neg_fpr,
            "latency_mean_ms": round(avg_latency, 2),
            "latency_p50_ms": round(p50_latency, 2),
            "latency_p95_ms": round(p95_latency, 2),
            "total_prompt_tokens": total_prompt_tokens,
            "total_completion_tokens": total_completion_tokens,
            "estimated_cost_per_1k_usd": round(cost_per_1k_usd, 4),
        },
        "binary_report": rep_binary,
        "category_report": rep_category,
        "csv_report_path": csv_path,
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=2)

    print(f"Binary Acc: {acc_binary * 100:.2f}% | Binary Macro-F1: {summary_data['metrics']['binary_macro_f1']:.4f}")
    print(f"Category Acc: {acc_category * 100:.2f}% | Category Macro-F1: {summary_data['metrics']['category_macro_f1']:.4f}")
    print(f"FPR (All): {overall_fpr * 100:.2f}% | FPR (Hard Negatives): {hard_neg_fpr * 100:.2f}%")
    print(
        f"Latency P50/P95: {p50_latency:.1f}ms / {p95_latency:.1f}ms | Cost/1k req: ${cost_per_1k_usd:.4f}"
    )
    print(f"Đã lưu báo cáo: {json_path}")

    return summary_data


def run_stt_wer_benchmark(manifest_path: str, stt_mode: str = "api", model_size: str = "base") -> Dict[str, Any]:
    """Đo Word Error Rate (WER) cho tập audio thực tế khi người dùng bổ sung file ghi âm."""
    if not os.path.exists(manifest_path):
        print(f"[STT Benchmark] Bỏ qua vì chưa có file manifest tại: {manifest_path}")
        return {}

    with open(manifest_path, "r", encoding="utf-8") as f:
        audio_items = json.load(f)

    stt = SpeechToTextService(mode=stt_mode, model_size=model_size)
    wers = []
    for item in tqdm(audio_items, desc="[STT-WER]"):
        hyp = stt.transcribe(item["audio_path"], language="vi")
        score = stt.compute_wer(item["reference_text"], hyp)
        wers.append(score)

    mean_wer = round(float(np.mean(wers)), 4) if wers else 0.0
    print(f"[STT Benchmark] Mode={stt_mode} | Samples={len(wers)} | Mean WER={mean_wer * 100:.2f}%")
    return {"stt_mode": stt_mode, "samples": len(wers), "mean_wer": mean_wer}


def main():
    parser = argparse.ArgumentParser(description="Chạy benchmark kiểm thử AI Moderation Core (Giai đoạn 1)")
    parser.add_argument(
        "--strategy",
        type=str,
        default="cot",
        choices=list(STRATEGY_REGISTRY.keys()) + ["all"],
        help="Chiến lược Prompt hoặc 'all' để chạy đối chứng cả 3",
    )
    parser.add_argument("--model", type=str, default="gpt-4o-mini")
    parser.add_argument("--dataset", type=str, default="benchmarks/datasets/ground_truth.json")
    parser.add_argument("--output_dir", type=str, default="benchmarks/reports")
    parser.add_argument("--eval-stt", action="store_true", help="Chạy kèm đo WER nếu có audio_manifest.json")
    parser.add_argument(
        "--audio-manifest", type=str, default="benchmarks/datasets/raw_audio/audio_manifest.json"
    )
    parser.add_argument("--stt-mode", type=str, default="api", choices=["api", "local"])
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    with open(args.dataset, "r", encoding="utf-8") as f:
        ground_truth = json.load(f)

    strategies_to_run = list(STRATEGY_REGISTRY.keys()) if args.strategy == "all" else [args.strategy]
    summaries = []

    for strat in strategies_to_run:
        summary = evaluate_strategy(
            strategy_name=strat,
            model_name=args.model,
            ground_truth=ground_truth,
            output_dir=args.output_dir,
        )
        summaries.append(summary)

    if len(summaries) > 1:
        print("\n=== BẢNG SO SÁNH ĐỐI CHỨNG CÁC CHIẾN LƯỢC PROMPT ===")
        comp_rows = [
            {
                "Strategy": s["strategy"],
                "Binary_F1": s["metrics"]["binary_macro_f1"],
                "Category_F1": s["metrics"]["category_macro_f1"],
                "FPR": s["metrics"]["overall_fpr"],
                "HardNeg_FPR": s["metrics"]["hard_negative_fpr"],
                "P50_ms": s["metrics"]["latency_p50_ms"],
                "P95_ms": s["metrics"]["latency_p95_ms"],
                "Cost_1k_USD": s["metrics"]["estimated_cost_per_1k_usd"],
            }
            for s in summaries
        ]
        print(pd.DataFrame(comp_rows).to_string(index=False))

    if args.eval_stt:
        run_stt_wer_benchmark(manifest_path=args.audio_manifest, stt_mode=args.stt_mode)


if __name__ == "__main__":
    main()