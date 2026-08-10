"""
ex05_backprop.py — 純 numpy 手寫一個 2-4-1 小神經網路，親眼看它學會

對應講義：week4/handout.md 第 7 節（反向傳播）

先說重點：你不需要看懂這支程式的每一行數學。
這支程式存在的目的，是讓你「親眼看到」兩件事：
1. loss（錯誤程度）隨著訓練一路下降 —— 蒙眼下山，每一步都往低處走
2. 決策邊界從一條亂畫的線，慢慢變成合理的分界 —— 模型真的在「學」

做的事：
1. 從 beats.csv 只取 2 個特徵（pre_rr、post_pre_ratio），因為 2 維才畫得出決策邊界
2. 手寫 2-4-1 網路（輸入 2 個數字 → 中間 4 個神經元 → 輸出 1 個機率）
   sigmoid 當活化函數、cross-entropy 當 loss、反向傳播算梯度、梯度下降更新
3. 訓練途中每隔一段拍一張「決策邊界快照」，最後拼成 ex05_boundary.png（4 格演化）
4. loss 下降曲線存成 ex05_loss.png
5. 結尾用 sklearn 的 MLPClassifier 三行做出同一件事，
   並把它的 accuracy 跟 ex03 的兩個模型並列印出

預期產出：week4/figures/ex05_boundary.png、week4/figures/ex05_loss.png
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
FIGS = HERE / "figures"
FIGS.mkdir(exist_ok=True)

FEATURES_2D = ["pre_rr", "post_pre_ratio"]  # 只用 2 個特徵，才能畫 2D 決策邊界
FEATURES_ALL = ["pre_rr", "post_rr", "pre_rr_ratio", "post_pre_ratio"]

EPOCHS = 4000
LEARNING_RATE = 1.0  # 每一步跨多大（特徵已標準化，這個步伐走得穩）
SNAPSHOT_EPOCHS = [0, 20, 100, 4000]  # 什麼時候拍決策邊界快照（前期學最快，快照拍密一點）


def sigmoid(z: np.ndarray) -> np.ndarray:
    """把任何數字壓進 0~1 之間 —— 當「機率」用。"""
    return 1.0 / (1.0 + np.exp(-z))


class TinyNet:
    """2-4-1 的迷你神經網路：2 個輸入 → 4 個隱藏神經元 → 1 個輸出機率。"""

    def __init__(self, rng: np.random.Generator):
        # 權重從小亂數出發（蒙眼下山的「隨機起點」）
        self.W1 = rng.normal(0.0, 0.5, size=(2, 4))
        self.b1 = np.zeros(4)
        self.W2 = rng.normal(0.0, 0.5, size=(4, 1))
        self.b2 = np.zeros(1)

    def forward(self, X: np.ndarray) -> np.ndarray:
        """往前算：輸入 → 隱藏層 → 輸出機率。順便把中間值留著，反向傳播要用。"""
        self.X = X
        self.a1 = sigmoid(X @ self.W1 + self.b1)  # 隱藏層 4 個神經元的輸出
        self.p = sigmoid(self.a1 @ self.W2 + self.b2)  # 最後輸出：是 V 的機率
        return self.p

    def loss(self, y: np.ndarray) -> float:
        """cross-entropy：猜錯得越離譜，罰得越重。"""
        p = np.clip(self.p, 1e-12, 1 - 1e-12)  # 避免 log(0) 爆炸
        return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))

    def backward(self, y: np.ndarray, lr: float) -> None:
        """反向傳播：從輸出的錯誤往回推，逐層算出「誰該負多少責任」（梯度），
        然後每個權重朝「讓錯誤變小」的方向修一小步。"""
        n = len(y)
        # 輸出層的錯：預測機率 - 正確答案（cross-entropy + sigmoid 的美妙化簡）
        dz2 = (self.p - y) / n
        dW2 = self.a1.T @ dz2
        db2 = dz2.sum(axis=0)
        # 把錯「分攤」回隱藏層的每個神經元（乘上它們各自的影響力 W2）
        da1 = dz2 @ self.W2.T
        dz1 = da1 * self.a1 * (1 - self.a1)  # sigmoid 的斜率
        dW1 = self.X.T @ dz1
        db1 = dz1.sum(axis=0)
        # 梯度下降：往坡下走一步
        self.W1 -= lr * dW1
        self.b1 -= lr * db1
        self.W2 -= lr * dW2
        self.b2 -= lr * db2


def plot_boundary(ax, net, X_raw, y, mean, std, title):
    """在「原始單位」的平面上畫決策邊界（網格點先標準化再丟進網路）。"""
    x_lo, x_hi = X_raw[:, 0].min() - 0.1, X_raw[:, 0].max() + 0.1
    y_lo, y_hi = X_raw[:, 1].min() - 0.2, X_raw[:, 1].max() + 0.2
    gx, gy = np.meshgrid(np.linspace(x_lo, x_hi, 220), np.linspace(y_lo, y_hi, 220))
    grid = np.column_stack([gx.ravel(), gy.ravel()])
    proba = net.forward((grid - mean) / std).reshape(gx.shape)

    ax.contourf(gx, gy, proba, levels=[0, 0.5, 1], alpha=0.25)
    ax.contour(gx, gy, proba, levels=[0.5], linewidths=1.5)
    for label, name, marker in [(0, "N 正常", "o"), (1, "V 早期收縮", "^")]:
        m = y.ravel() == label
        ax.scatter(X_raw[m, 0], X_raw[m, 1], s=6, alpha=0.3, marker=marker, label=name)
    ax.set_title(title)
    ax.set_xlabel("pre_rr（秒）")
    ax.set_ylabel("post_rr / pre_rr（比值）")


def main() -> None:
    df = pd.read_csv(HERE / "beats.csv")
    y_all = df["label"].to_numpy()

    # 跟 ex03 同一組切法（random_state=42），accuracy 才能公平對照
    X2_train, X2_test, y_train, y_test = train_test_split(
        df[FEATURES_2D].to_numpy(), y_all, test_size=0.2, stratify=y_all, random_state=42
    )

    # 標準化：兩個特徵單位不同（秒 vs 比值），先各自變成「平均 0、標準差 1」
    # 網路才不會偏心對待數值比較大的那個特徵
    mean, std = X2_train.mean(axis=0), X2_train.std(axis=0)
    Xs_train = (X2_train - mean) / std
    ys_train = y_train.reshape(-1, 1).astype(float)

    rng = np.random.default_rng(42)
    net = TinyNet(rng)

    print("=" * 60)
    print("手寫 2-4-1 神經網路：蒙眼下山開始")
    print("=" * 60)
    print(f"  訓練集 {len(Xs_train)} 拍，特徵：{FEATURES_2D}，共訓練 {EPOCHS} 輪\n")

    losses = []
    snapshots = {}  # epoch -> 拍快照用的網路權重複本

    def save_snapshot(epoch):
        copy = TinyNet(np.random.default_rng(0))
        copy.W1, copy.b1 = net.W1.copy(), net.b1.copy()
        copy.W2, copy.b2 = net.W2.copy(), net.b2.copy()
        snapshots[epoch] = copy

    for epoch in range(EPOCHS + 1):
        net.forward(Xs_train)
        losses.append(net.loss(ys_train))
        if epoch in SNAPSHOT_EPOCHS:
            save_snapshot(epoch)
            print(f"  第 {epoch:>4d} 輪：loss = {losses[-1]:.4f}（拍下決策邊界快照）")
        if epoch < EPOCHS:
            net.backward(ys_train, LEARNING_RATE)

    # ---- 決策邊界演化圖（4 格）----
    fig, axes = plt.subplots(1, len(SNAPSHOT_EPOCHS), figsize=(17, 4.2))
    for ax, epoch in zip(axes, SNAPSHOT_EPOCHS):
        title = f"第 {epoch} 輪" + ("（隨機起點）" if epoch == 0 else "")
        plot_boundary(ax, snapshots[epoch], X2_train, y_train, mean, std, title)
    axes[0].legend(loc="upper right", markerscale=2)
    fig.suptitle("決策邊界的演化：從亂畫到合理（背景色 = 模型的判斷區域）", y=1.02)
    fig.tight_layout()
    out1 = FIGS / "ex05_boundary.png"
    fig.savefig(out1, dpi=150, bbox_inches="tight")
    plt.close(fig)

    # ---- loss 下降曲線 ----
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(losses)
    ax.set_xlabel("訓練輪數（epoch）")
    ax.set_ylabel("cross-entropy loss（錯誤程度）")
    ax.set_title("蒙眼下山的軌跡：loss 一路走低")
    fig.tight_layout()
    out2 = FIGS / "ex05_loss.png"
    fig.savefig(out2, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"\n  已存圖：{out1.relative_to(HERE.parent)}、{out2.relative_to(HERE.parent)}")

    # ---- 手寫網路在測試集上的 accuracy ----
    p_test = net.forward((X2_test - mean) / std)
    acc_hand = float(((p_test.ravel() >= 0.5).astype(int) == y_test).mean())

    # ---- sklearn 三行對照：同一件事，MLPClassifier 幫你全包 ----
    mlp = MLPClassifier(hidden_layer_sizes=(4,), random_state=42, max_iter=3000)
    mlp.fit(Xs_train, y_train)
    acc_mlp = mlp.score((X2_test - mean) / std, y_test)

    # ---- ex03 的兩個模型（4 特徵）重算一次，湊成總對照表 ----
    X4_train, X4_test, _, _ = train_test_split(
        df[FEATURES_ALL], y_all, test_size=0.2, stratify=y_all, random_state=42
    )
    acc_lr = LogisticRegression(max_iter=1000).fit(X4_train, y_train).score(X4_test, y_test)
    acc_rf = (
        RandomForestClassifier(random_state=42).fit(X4_train, y_train).score(X4_test, y_test)
    )

    print("\n" + "=" * 60)
    print("四個模型的測試集 accuracy 總對照")
    print("=" * 60)
    print(f"  手寫 2-4-1 網路（2 特徵）        = {acc_hand:.4f}（{acc_hand:.1%}）")
    print(f"  MLPClassifier（2 特徵，3 行程式）= {acc_mlp:.4f}（{acc_mlp:.1%}）")
    print(f"  LogisticRegression（4 特徵，ex03）= {acc_lr:.4f}（{acc_lr:.1%}）")
    print(f"  RandomForest（4 特徵，ex03）      = {acc_rf:.4f}（{acc_rf:.1%}）")
    print("\n  你剛剛手寫的那坨數學，sklearn 三行就做完了——")
    print("  但現在你知道那三行的肚子裡，就是 forward、loss、backward 的迴圈。")


if __name__ == "__main__":
    main()
