import os
import sys
import json
import time
import argparse
import pandas as pd
from tqdm import tqdm
from sklearn.metrics import classification_report, accuracy_score

from moderation_core.schemas import ContentPayload
from moderation_core.engine import ModerationEngine
from moderation_core.strategies.zero_shot import ZeroShotStrategy
from moderation_core.strategies.few_shot import FewShotStrategy
from moderation_core.strategies.cot import ChainOfThoughtStrategy


def get_strategy(strategy_type: str):
    if strategy_type == "zero_shot":
        return ZeroShotStrategy()
    elif strategy_type == "few_shot":
        return FewShotStrategy()
    elif strategy_type == "cot":
        return ChainOfThoughtStrategy()
    raise ValueError(f"Chiến lược không hỗ trợ: {strategy_type}")


def main():
    parser = argparse.ArgumentParser(description="Chạy benchmark kiểm thử AI Moderation Core")
    parser.add_argument("--strategy", type=str, default="cot", choices=["zero_shot", "few_shot", "cot"])
    parser.add_argument("--model", type=str, default="gpt-4o-mini")
    parser.add_argument("--dataset", type=str, default="benchmarks/datasets/ground_truth.json")
    parser.add_argument("--output_dir", type=str, default="benchmarks/reports")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    with open(args.dataset, "r", encoding="utf-8") as f:
        ground_truth = json.load(f)

    strategy = get_strategy(args.strategy)
    engine = ModerationEngine(strategy=strategy, model_name=args.model)

    print(f"=== BẮT ĐẦU BENCHMARK: Model={args.model} | Strategy={args.strategy} | Samples={len(ground_truth)} ===")

    y_true_binary = []
    y_pred_binary = []
    y_true_category = []
    y_pred_category = []
    
    logs = []

    for item in tqdm(ground_truth):
        payload = ContentPayload(text=item["text"], context_type=item["context_type"])
        
        try:
            res = engine.evaluate(payload)
            pred_violation = res.is_violation
            pred_category = res.violations[0].category.value if res.violations else "SAFE"
            latency = res.processing_time_ms
        except Exception as e:
            print(f"Lỗi khi đánh giá mẫu {item['id']}: {e}")
            pred_violation = False
            pred_category = "SAFE"
            latency = 0.0

        expected_cat = item["expected"]["expected_category"]
        expected_viol = item["expected"]["is_violation"]

        y_true_binary.append(expected_viol)
        y_pred_binary.append(pred_violation)
        y_true_category.append(expected_cat)
        y_pred_category.append(pred_category)

        logs.append({
            "id": item["id"],
            "text": item["text"],
            "expected_viol": expected_viol,
            "pred_viol": pred_violation,
            "expected_category": expected_cat,
            "pred_category": pred_category,
            "latency_ms": latency
        })

    # Tính toán các chỉ số thống kê
    acc_binary = accuracy_score(y_true_binary, y_pred_binary)
    rep_binary = classification_report(y_true_binary, y_pred_binary, output_dict=True, zero_division=0)
    rep_category = classification_report(y_true_category, y_pred_category, output_dict=True, zero_division=0)

    avg_latency = sum(l["latency_ms"] for l in logs) / max(len(logs), 1)

    print("\n--- KẾT QUẢ TỔNG QUAN ---")
    print(f"Binary Detection Accuracy: {acc_binary * 100:.2f}%")
    print(f"Binary F1-Score (Macro):  {rep_binary['macro avg']['f1-score']:.4f}")
    print(f"Category F1-Score (Macro): {rep_category['macro avg']['f1-score']:.4f}")
    print(f"Average Latency:          {avg_latency:.2f} ms")

    # Xuất báo cáo CSV & JSON
    timestamp = int(time.time())
    csv_path = os.path.join(args.output_dir, f"benchmark_{args.strategy}_{timestamp}.csv")
    json_path = os.path.join(args.output_dir, f"summary_{args.strategy}_{timestamp}.json")

    pd.DataFrame(logs).to_csv(csv_path, index=False, encoding="utf-8-sig")

    summary_data = {
        "strategy": args.strategy,
        "model": args.model,
        "total_samples": len(ground_truth),
        "binary_accuracy": acc_binary,
        "binary_report": rep_binary,
        "category_report": rep_category,
        "average_latency_ms": avg_latency
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=2)

    print(f"\nĐã lưu chi tiết tại: {csv_path}")
    print(f"Đã lưu chỉ số tổng hợp tại: {json_path}")


if __name__ == "__main__":
    main()