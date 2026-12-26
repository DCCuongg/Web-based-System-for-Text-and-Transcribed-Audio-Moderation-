import argparse
import json
import os
import re
import time
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from tqdm import tqdm

from moderation_core.engine import ModerationEngine
from moderation_core.schemas import ContentPayload
from moderation_core.strategies import STRATEGY_REGISTRY, get_strategy
from moderation_core.stt import SpeechToTextService


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def _pick_primary_category(res) -> str:
    if not res.violations:
        return "SAFE"
    for v in res.violations:
        if v.severity == res.max_severity:
            return v.category.value
    return res.violations[0].category.value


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

    sev_true: List[str] = []
    sev_pred: List[str] = []
    act_true: List[str] = []
    act_pred: List[str] = []

    multi_label_hits: List[float] = []
    snippet_hits: List[float] = []
    error_count = 0

    logs: List[Dict[str, Any]] = []

    for item in tqdm(ground_truth, desc=f"[{strategy_name}]"):
        payload = ContentPayload(text=item["text"], context_type=item.get("context_type", "post"))
        expected = item["expected"]
        expected_cat = expected["expected_category"]
        expected_viol = bool(expected["is_violation"])
        expected_sev = expected.get("max_severity")
        expected_action = expected.get("suggested_action")
        expected_secondary = expected.get("secondary_categories") or []
        expected_snippets = expected.get("expected_snippet_keywords") or []
        is_hard_neg = bool(item.get("is_hard_negative", False))

        all_pred_cats = set()
        all_snippets: List[str] = []
        reasoning_steps_json: Optional[str] = None
        analysis_summary: Optional[str] = None
        pred_action = "ERROR"

        try:
            res = engine.evaluate(payload)
            pred_violation = bool(res.is_violation)
            pred_category = _pick_primary_category(res)
            pred_severity = res.max_severity.value
            pred_action = res.suggested_action
            all_pred_cats = {v.category.value for v in res.violations}
            all_snippets = [s for v in res.violations for s in v.flagged_snippets]
            raw_steps = getattr(res, "reasoning_steps", None)
            reasoning_steps_json = (
                json.dumps(raw_steps, ensure_ascii=False) if raw_steps is not None else None
            )
            analysis_summary = res.analysis_summary
            latency = res.processing_time_ms or 0.0
            prompt_tokens = res.token_usage.prompt_tokens
            completion_tokens = res.token_usage.completion_tokens
            cost_usd = res.token_usage.estimated_cost_usd
            error_msg = None
        except Exception as exc:
            print(f"Lỗi tại mẫu {item['id']}: {exc}")
            error_count += 1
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

        if expected_sev is not None:
            sev_true.append(expected_sev)
            sev_pred.append(pred_severity)

        if expected_action is not None:
            act_true.append(expected_action)
            act_pred.append(pred_action)

        if expected_secondary:
            required_cats = {expected_cat, *expected_secondary}
            multi_label_hit: Optional[bool] = required_cats.issubset(all_pred_cats)
            multi_label_hits.append(1.0 if multi_label_hit else 0.0)
        else:
            multi_label_hit = None

        if expected_snippets:
            haystack = _normalize_ws(" ".join(all_snippets))
            matched = sum(1 for kw in expected_snippets if _normalize_ws(kw) in haystack)
            snippet_kw_hit: Optional[float] = round(matched / len(expected_snippets), 4)
            snippet_hits.append(snippet_kw_hit)
        else:
            snippet_kw_hit = None

        logs.append(
            {
                "id": item["id"],
                "context_type": item.get("context_type", "post"),
                "is_hard_negative": is_hard_neg,
                "target_weakness": item.get("target_weakness"),
                "text": item["text"],
                "expected_viol": expected_viol,
                "pred_viol": pred_violation,
                "expected_category": expected_cat,
                "pred_category": pred_category,
                "all_pred_categories": ";".join(sorted(all_pred_cats)) if all_pred_cats else "SAFE",
                "expected_severity": expected_sev,
                "pred_severity": pred_severity,
                "expected_action": expected_action,
                "pred_action": pred_action,
                "is_correct_category": expected_cat == pred_category,
                "is_correct_severity": (expected_sev == pred_severity) if expected_sev is not None else None,
                "is_correct_action": (expected_action == pred_action) if expected_action is not None else None,
                "multi_label_hit": multi_label_hit,
                "snippet_hit_rate": snippet_kw_hit,
                "flagged_snippets": json.dumps(all_snippets, ensure_ascii=False) if all_snippets else None,
                "reasoning_steps": reasoning_steps_json,
                "analysis_summary": analysis_summary,
                "latency_ms": latency,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "cost_usd": cost_usd,
                "error": error_msg,
            }
        )

    # 1. Accuracy & Macro-F1 (2 tầng) + Severity / Action / Multi-label / Snippet
    acc_binary = float(accuracy_score(y_true_binary, y_pred_binary))
    rep_binary = classification_report(y_true_binary, y_pred_binary, output_dict=True, zero_division=0)
    acc_category = float(accuracy_score(y_true_category, y_pred_category))
    rep_category = classification_report(y_true_category, y_pred_category, output_dict=True, zero_division=0)

    acc_severity = round(float(accuracy_score(sev_true, sev_pred)), 4) if sev_true else None
    acc_action = round(float(accuracy_score(act_true, act_pred)), 4) if act_true else None
    multi_label_hit_rate = round(float(np.mean(multi_label_hits)), 4) if multi_label_hits else None
    snippet_hit_rate = round(float(np.mean(snippet_hits)), 4) if snippet_hits else None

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
    avg_prompt_tokens = round(total_prompt_tokens / max(len(logs), 1), 1)
    avg_completion_tokens = round(total_completion_tokens / max(len(logs), 1), 1)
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
        "error_count": error_count,
        "metrics": {
            "binary_accuracy": round(acc_binary, 4),
            "binary_macro_f1": round(rep_binary["macro avg"]["f1-score"], 4),
            "category_accuracy": round(acc_category, 4),
            "category_macro_f1": round(rep_category["macro avg"]["f1-score"], 4),
            "severity_accuracy": acc_severity,
            "action_accuracy": acc_action,
            "multi_label_hit_rate": multi_label_hit_rate,
            "snippet_hit_rate": snippet_hit_rate,
            "overall_fpr": overall_fpr,
            "hard_negative_fpr": hard_neg_fpr,
            "latency_mean_ms": round(avg_latency, 2),
            "latency_p50_ms": round(p50_latency, 2),
            "latency_p95_ms": round(p95_latency, 2),
            "total_prompt_tokens": total_prompt_tokens,
            "total_completion_tokens": total_completion_tokens,
            "avg_prompt_tokens": avg_prompt_tokens,
            "avg_completion_tokens": avg_completion_tokens,
            "estimated_cost_per_1k_usd": round(cost_per_1k_usd, 4),
        },
        "binary_report": rep_binary,
        "category_report": rep_category,
        "csv_report_path": csv_path,
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=2)

    sev_str = f"{acc_severity * 100:.2f}%" if acc_severity is not None else "N/A"
    act_str = f"{acc_action * 100:.2f}%" if acc_action is not None else "N/A"
    ml_str = f"{multi_label_hit_rate * 100:.2f}%" if multi_label_hit_rate is not None else "N/A"
    snip_str = f"{snippet_hit_rate * 100:.2f}%" if snippet_hit_rate is not None else "N/A"

    print(
        f"Errors: {error_count} | Binary Acc: {acc_binary * 100:.2f}% | Binary Macro-F1: {summary_data['metrics']['binary_macro_f1']:.4f}"
    )
    print(f"Category Acc: {acc_category * 100:.2f}% | Category Macro-F1: {summary_data['metrics']['category_macro_f1']:.4f}")
    print(f"Severity Acc: {sev_str} | Action Acc: {act_str} | Multi-label Hit: {ml_str} | Snippet Hit: {snip_str}")
    print(f"FPR (All): {overall_fpr * 100:.2f}% | FPR (Hard Negatives): {hard_neg_fpr * 100:.2f}%")
    print(
        f"Latency P50/P95: {p50_latency:.1f}ms / {p95_latency:.1f}ms | Avg OutTok: {avg_completion_tokens} | Cost/1k req: ${cost_per_1k_usd:.4f}"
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
        default="cot_v2",
        choices=list(STRATEGY_REGISTRY.keys()) + ["all"],
        help="Chiến lược Prompt hoặc 'all' để chạy đối chứng tất cả",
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
                "Ver": s["prompt_version"],
                "Errors": s["error_count"],
                "Bin_F1": s["metrics"]["binary_macro_f1"],
                "Cat_F1": s["metrics"]["category_macro_f1"],
                "Sev_Acc": s["metrics"]["severity_accuracy"],
                "Act_Acc": s["metrics"]["action_accuracy"],
                "MultiLbl": s["metrics"]["multi_label_hit_rate"],
                "Snip_Hit": s["metrics"]["snippet_hit_rate"],
                "HN_FPR": s["metrics"]["hard_negative_fpr"],
                "Avg_OutTok": s["metrics"]["avg_completion_tokens"],
                "P50_ms": s["metrics"]["latency_p50_ms"],
                "Cost_1k": s["metrics"]["estimated_cost_per_1k_usd"],
            }
            for s in summaries
        ]
        print(pd.DataFrame(comp_rows).to_string(index=False))

    if args.eval_stt:
        run_stt_wer_benchmark(manifest_path=args.audio_manifest, stt_mode=args.stt_mode)


if __name__ == "__main__":
    main()
