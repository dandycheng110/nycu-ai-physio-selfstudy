"""
ex04_evaluate.py — 混淆矩陣、precision/recall，以及決策門檻的取捨

對應講義：week4/handout.md 第 6 節（模型評估）

這支程式做的事：
1. 沿用 ex03 的切法（同一組 random_state），對兩個模型印
   confusion_matrix + classification_report，
   並把兩個混淆矩陣並排存成 ex04_confusion.png
2. 示範「調決策門檻」：模型輸出的是 0~1 的機率（predict_proba），
   預設 0.5 以上喊 V。把門檻調高或調低，漏診（FN）和誤報（FP）會互相消長，
   印一個對照表給你看。

一個誠實的說明：
在 106 + 119「同病人內」切訓練/測試，4 個特徵的模型是滿分的——
混淆矩陣裡 FN、FP 都是 0，門檻怎麼調都看不出消長。
所以第 2 部分故意只用 post_rr 一個特徵訓練一個「比較弱」的模型，
讓它犯錯，你才看得到門檻移動時漏診與誤報的蹺蹺板。
（滿分別高興太早：hw4 會讓你看「換一個病人測」的真相。）

預期產出：week4/figures/ex04_confusion.png + 終端機的門檻對照表
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    classification_report,
    confusion_matrix,
)
from sklearn.model_selection import train_test_split

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
FIGS = HERE / "figures"
FIGS.mkdir(exist_ok=True)

FEATURES = ["pre_rr", "post_rr", "pre_rr_ratio", "post_pre_ratio"]
CLASS_NAMES = ["N（正常）", "V（早期收縮）"]


def main() -> None:
    df = pd.read_csv(HERE / "beats.csv")
    X, y = df[FEATURES], df["label"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    models = {
        "LogisticRegression": LogisticRegression(max_iter=1000),
        "RandomForest": RandomForestClassifier(random_state=42),
    }

    # ---------- 第 1 部分：混淆矩陣 + classification_report ----------
    print("=" * 62)
    print("第 1 部分：混淆矩陣與 classification_report（4 特徵完整模型）")
    print("=" * 62)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    for ax, (name, model) in zip(axes, models.items()):
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)

        cm = confusion_matrix(y_test, y_pred)
        tn, fp, fn, tp = cm.ravel()
        print(f"\n[{name}]")
        print(f"  TN（正常判成正常）= {tn}   FP（正常誤報成病）= {fp}")
        print(f"  FN（病拍漏掉！） = {fn}   TP（病拍抓到）    = {tp}")
        print(classification_report(y_test, y_pred, target_names=CLASS_NAMES))

        ConfusionMatrixDisplay(cm, display_labels=CLASS_NAMES).plot(
            ax=ax, colorbar=False, values_format="d"
        )
        ax.set_title(name)
        ax.set_xlabel("模型預測")
        ax.set_ylabel("醫師標註（真相）")
    fig.suptitle("兩模型的混淆矩陣（測試集 798 拍）", y=1.02)
    fig.tight_layout()
    out = FIGS / "ex04_confusion.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"已存圖：{out.relative_to(HERE.parent)}")

    print("\n  兩個模型都滿分？先別慶祝——這是「同病人內」切資料的結果：")
    print("  訓練集和測試集來自同兩個人，PVC 的長相幾乎一模一樣。")
    print("  hw4 會讓你把模型拿去測「沒看過的病人」，故事就不同了。")

    # ---------- 第 2 部分：決策門檻的蹺蹺板 ----------
    print("\n" + "=" * 62)
    print("第 2 部分：調決策門檻，看漏診（FN）與誤報（FP）消長")
    print("=" * 62)
    print("  完整模型太準，門檻怎麼調都是 0 錯誤，看不出取捨。")
    print("  改用只有 post_rr（代償性停頓）一個特徵的弱模型來示範：\n")

    weak = LogisticRegression(max_iter=1000)
    weak.fit(X_train[["post_rr"]], y_train)
    proba_v = weak.predict_proba(X_test[["post_rr"]])[:, 1]  # 每一拍「是 V」的機率

    header = f"  {'門檻':>4} | {'FN 漏診':>7} | {'FP 誤報':>7} | {'precision':>9} | {'recall':>7}"
    print(header)
    print("  " + "-" * (len(header) - 2))
    for thr in [0.1, 0.3, 0.5, 0.7, 0.9]:
        y_pred = (proba_v >= thr).astype(int)  # 機率過門檻才喊 V
        tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()
        precision = tp / (tp + fp) if (tp + fp) else float("nan")
        recall = tp / (tp + fn) if (tp + fn) else float("nan")
        print(f"  {thr:>4.1f} | {fn:>7d} | {fp:>7d} | {precision:>9.3f} | {recall:>7.3f}")

    print("\n  怎麼讀這張表：")
    print("  → 門檻調低（0.1）：寧可錯殺，漏診變少、誤報變多 → recall 高、precision 低")
    print("  → 門檻調高（0.9）：非常確定才喊病，誤報變少、漏診變多 → precision 高、recall 低")
    print("  → 醫療警報系統通常寧願誤報也不要漏診：漏掉的病拍沒有第二次機會。")


if __name__ == "__main__":
    main()
