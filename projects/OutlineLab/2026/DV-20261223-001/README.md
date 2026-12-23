# 背景輪郭を描くとき、どの変更が GPU 時間を短縮したか

**DV-20261223-001 • 2026-12-23 • 事後登録 • 条件付き**  
RX 5700 XT、Windows Player、Unity 6000.0.59f2、D3D11、1920×1080、最大幅2px。法線なしは D が全背景で最短。法線ありは B が集計上最短だが、D との差は約1.7〜2.3%で2巡のみ。個別の最速値を別環境の既定値にしない。

## 比較条件

対象は同じ静止カメラのスクリーンスペース輪郭。OFF は Feature を止め、A は個別 Load、B は A の重複判定・中心幅の再計算を減らし可視性判定を共通化。C は B から 2×2 Gather・探索順・動的添字・内側ループをまとめて変更。D は C に最前面の深度と内部線の到達上限による棄却を追加。OFF は法線指定によらず両パスなし。元のジオメトリ輪郭との比較は未実施。

配布設定は URP Forward、MSAA なし、Render Scale 1、各試行90フレーム除外後180回取得。各条件で OFF→A→B→C→D、その逆順。D が連続するので順序や温度の影響は残る。配布指定 Editor は 6000.0.62f1。実測環境は [manifest](manifest.json) に記録した実行時の値を優先する。

## 観測結果

[60試行の集計](summary.csv) のキーは scene / normal_requested / variant / round。単位はフレーム全体の GPU ms。各巡の中央値の算術平均。差は丸め前の値から計算。

| 背景 | 法線 | A | B | C | D | A→D 短縮 |
|---|---|---:|---:|---:|---:|---:|
| Wall | OFF | 0.679 | 0.652 | 0.934 | 0.453 | 33.34% |
| Room | OFF | 0.727 | 0.706 | 1.011 | 0.519 | 28.66% |
| Fence | OFF | 1.051 | 1.030 | 1.275 | 0.912 | 13.22% |
| Wall | ON | 1.265 | 1.162 | 1.460 | 1.183 | 6.50% |
| Room | ON | 1.340 | 1.169 | 1.465 | 1.188 | 11.30% |
| Fence | ON | 1.718 | 1.502 | 1.799 | 1.536 | 10.59% |

- 10,800件中10,606件が有効。無効194件の内訳は OFF 181、C 2、D 11。欠測と重複カウンターはいずれも0。登録時に元フレームから全試行の中央値と最近順位法の p95 を照合。OFF との差に深度準備や背景再描画も含む。
- Fence / False / D の p95 は正順1.51448ms、逆順1.07864ms。正順は A の1.16328msを上回る。中央値の短縮だけでは安定性を保証できない。
- B→C は全条件で19.75〜43.38%増加。C→D は14.61〜51.56%短縮。取得後の詳細判定を省く価値を示唆するが、原因の特定は保留。

## 証拠の境界と次の検証

最大幅2pxで早期終了しない画面内の近傍参照は B が24 Load、C/D が9 Gather・36成分。命令数、固有Texel、VRAM転送量は別。D は Gather 後に棄却する。Assembly、キャッシュミス、Texture Unit の飽和、VGPR、スピル、Wave 幅と有効 Lane は未計測。仮想32 Lane のモデルはハードウェアの測定値に含めない。

補助検証では計算部を GLSL に移した llvmpipe 比較で各方式5,116,608画素、A との最大不透明度差は約1.19×10⁻⁷。float32 の UV 往復試算は横約0.000214px、縦約0.000059px。実機のテクセル一致は未確認。固有IDと実深度で4 LoadとGatherの対応を先に検証し、同じ探索順で取得方法・添字・棄却を独立に比較する。API変更時は別系列として測り直す。

## 保全・再集計

元4点の合計522,017バイト。Git には試行別CSV（LF、2,701バイト）と記録を保存。生ログ、端末情報全文、配布ZIPは重複保管せず、出典とハッシュを manifest に保持。元資料が失われた場合、時系列解析、別分位点の算出、元ソース復元はできない。既存の録画専用 report コマンドは対象外。このディレクトリで以下を実行する。

```python
import csv, hashlib, json, statistics
from pathlib import Path
p = Path('summary.csv')
assert hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() == json.loads(Path('manifest.json').read_text(encoding='utf8'))['result']['sha256']
with p.open() as f:
    rows = list(csv.DictReader(f))
d = {(r['scene'],r['normal_requested'],r['variant'],r['round']):float(r['gpu_median_ms']) for r in rows}
assert len(d) == len(rows) == 60
for scene, normal in dict.fromkeys(k[:2] for k in d):
    a,b,c,last = [statistics.mean(d[scene,normal,v,n] for n in '12') for v in 'ABCD']
    print(scene,normal,a,b,c,last,round(100*(1-last/a),2))
```
