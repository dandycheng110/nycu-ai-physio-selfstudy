"""
ex03_train.py — 用節拍特徵表訓練第一個分類模型

對應講義：week4/handout.md 第 5 節（機器學習第一課）

這支程式做的事：
1. 讀 ex02 產出的 week4/beats.csv（沒有的話請先跑 ex02_build_features.py）
2. 切訓練集 / 測試集（80% / 20%，stratify 保持兩類比例、random_state 固定結果）
3. 訓練兩個模型：LogisticRegression（畫一條直線分界）
   vs RandomForest（一群決策樹投票）
4. 印出兩模型的 accuracy，以及一個「什麼都不學」的無腦基準線

重點提示（幫 ex04 埋伏筆）：
accuracy 高不代表模型好。這份資料 N 佔約 76%，一個永遠喊「正常」的
無腦模型也有約 76% 的 accuracy——它一個病拍都沒抓到。
所以 accuracy 要跟基準線比，而且下一支 ex04 會用混淆矩陣拆開看。

預期產出：終端機文字（無圖）
"""

from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

HERE = Path(__file__).resolve().parent
FEATURES = ["pre_rr", "post_rr", "pre_rr_ratio", "post_pre_ratio"]


def load_split():
    """讀特徵表並切 train/test。ex04、ex05 也會用同一組切法，確保結果可對照。"""
    df = pd.read_csv(HERE / "beats.csv")
    X = df[FEATURES]
    y = df["label"]
    # stratify=y：切出來的訓練集與測試集，N/V 比例都跟原始資料一樣，
    # 不會運氣不好把 V 全切到同一邊。random_state=42：每次跑結果都相同。
    return train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)


def main() -> None:
    X_train, X_test, y_train, y_test = load_split()

    print("=" * 60)
    print("訓練兩個分類模型：N（正常）vs V（早期收縮）")
    print("=" * 60)
    print(f"  訓練集 {len(X_train)} 拍 / 測試集 {len(X_test)} 拍（80/20 切）")
    print(f"  使用特徵：{', '.join(FEATURES)}\n")

    # 模型一：邏輯迴歸 — 在特徵空間畫一條（超平面）直線當分界
    logreg = LogisticRegression(max_iter=1000)
    logreg.fit(X_train, y_train)
    acc_lr = logreg.score(X_test, y_test)

    # 模型二：隨機森林 — 幾百棵決策樹各自判斷再投票
    forest = RandomForestClassifier(random_state=42)
    forest.fit(X_train, y_train)
    acc_rf = forest.score(X_test, y_test)

    # 無腦基準線：永遠猜「N」（多數類）
    baseline = (y_test == 0).mean()

    print(f"  LogisticRegression accuracy = {acc_lr:.4f}（{acc_lr:.1%}）")
    print(f"  RandomForest       accuracy = {acc_rf:.4f}（{acc_rf:.1%}）")
    print(f"  無腦基準線（永遠喊 N）      = {baseline:.4f}（{baseline:.1%}）\n")

    print("  為何高 accuracy 不代表好？")
    print(f"  → 這份資料 N 佔多數，光是永遠喊「正常」就有 {baseline:.0%}。")
    print("  → accuracy 把「抓對病拍」和「抓對正常拍」混在一起算，")
    print("    看不出「漏掉幾個病拍」——對醫療來說那才是要命的數字。")
    print("  → 下一支 ex04_evaluate.py 用混淆矩陣把這四種對錯拆開看。")


if __name__ == "__main__":
    main()
