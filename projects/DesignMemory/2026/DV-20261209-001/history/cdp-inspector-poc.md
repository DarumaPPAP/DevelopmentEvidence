# CDP Inspector PoC — Phase 01

基点 main `2edc0a8787f329efa9f7c6998135b4b5286e657a59401fbe90a2939ceab0526c`。検証専用PR。Website限定。CDPの取得能力を確認し、正式Skillを固定する前に証拠と限界を明らかにする。Library/既存Skill/CLI/Schema/予算を変更しない。録画なし。

## 実行

```sh
python -m pip install -r tools/requirements.txt
python -m playwright install chromium
python tools/web_inspect.py --fixture --device pc --output .cache/cdp-poc/pc
python tools/web_inspect.py --fixture --device mobile --output .cache/cdp-poc/mobile
python -m unittest discover -s tools/tests -p test_web_inspect.py -v
```

ブラウザ検証は DESIGNMEMORY_CDP_TESTS=1。出力先は未作成ディレクトリ。既存端末設定 context_options を再利用。fixtureは Playwright route.fulfill で単一HTMLを供給し、それ以外を遮断。実URL受付なし、実サイトの探索・操作は未実装。CDP Sessionは独立contextでページ遷移前に監視開始。保存するのは限定した属性/Style/座標、AX role集計、イベント種別/受信時刻、候補要素のCSS/Listenerのみ。生DOM/JS/通信本文/認証情報は出力しない。行数・イベント上限超過や取得失敗は明示。汎用利用時のネットワーク隔離・リダイレクト/サブリソース制約・URL/属性の秘密除去は別途設計必須。

## Gate

PC: DOM/Layout、AX、Viewport、responsive領域、初回CSS animation、navigation/lifecycle/network、委譲click listener、hover style/適用ルール/transition event、menu状態、同一Document遷移。Mobile: 同じ観点からhoverを除きtapでmenu/navigation。プロトコルエラー・切り捨てゼロ。既知fixtureの観測能力を検証するもので、未知の候補発見率や全サイト網羅を測定しない。CSS疑似要素自体の変化、iframe/OOPIF、Shadow DOM、Canvas/WebGL、独自JS motion、複雑な初回Loading、Scroll探索、replay、State Graph、Plan Gateは後続。イベント受信時刻はPTS/実提示時刻ではない。

## 公式CLIとの比較（仕様調査、実測とは区別）

| 観点 | Playwright + CDP Session | Chrome DevTools CLI |
|---|---|---|
| 既存依存 | Python/Playwrightを再利用 | Node/npm、CLI/daemonの導入が必要 |
| 構造・操作 | DOMSnapshot、AX、明示した操作 | take_snapshot、hover/click、evaluate_script |
| CDPイベント購読 | Sessionから直接選択 | 公開Skillの標準コマンドで同等の任意購読は確認できず。追加調査が必要 |
| 出力 | 必要な根拠に正規化 | JSON/Markdown、UIDを使った操作 |
| 状態維持 | 同一Context・Session | daemon経由でページ状態維持 |
| 実行比較 | このPRでfixture計測 | 未実行。環境・CLI Version固定後に同じfixture、同じ操作・観測単位で比較 |

公式 [CDP DOMSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/) / [CSS](https://chromedevtools.github.io/devtools-protocol/tot/CSS/) / [DOMDebugger](https://chromedevtools.github.io/devtools-protocol/tot/DOMDebugger/) / [Animation](https://chromedevtools.github.io/devtools-protocol/tot/Animation/) / [Chrome DevTools CLI](https://developer.chrome.com/docs/devtools/agents/cli) / [公式Skill](https://github.com/ChromeDevTools/chrome-devtools-mcp/tree/main/skills/chrome-devtools-cli)。公式CLIは実行比較完了まで採用判断を確定しない。既存依存を優先したPoCであり、恒久的な追加依存は導入しない。


## 拡張検証 — Candidate Discovery / Active Probes

既存の固定操作Fixtureを残す。追加の `tools/web_explore.py` はCDP DOMSnapshotの描画要素とCSS/Listenerの信号を用いて、操作候補を抽出し、実操作で観測する。探索器へ正解表や対象IDリストを渡さない。正解表は `tools/cdp_explorer_fixture.py` の評価側のみ。PC/Mobileを独立して実行。各候補は新ページから再開し、上限64要素/32操作、20 stylesheet。CSSは単純な #id:hover のみを追加候補として扱う。複雑なCSS構文を網羅したとはみなさない。

- 正解はPC 11件・Mobile 6件の必須操作効果と、両端末の初回Animation、無変化ボタン、既知のidless challenge。各効果の固有根拠（特定状態、Style property、Canvas画素差分、URL、スクロールと表示変化）で判定する。必須合格率とchallengeを含む全既知効果の発見率を分ける。idless challengeの未検出を隠さない。未確認・エラー・切捨てを合格としない。unexpected observationsは別途記録し、探索が完全なPrecisionを得たと主張しない。
- CSS hover、疑似要素、JS pointer、委譲click、Canvas 2D、同一origin iframe、open Shadow DOM、SPA、IntersectionObserver/scroll、Loader。正式録画は行わない。画素差分はCanvas局所の状態変化であって、連続Motionや実提示時刻の検証ではない。
- 取得器の最大の制約：ユニークID、単一操作、bounded sampling、同一origin。idless/重複ID、閉じたShadow DOM、OOPIF、複雑なCSSセレクタ、WebGL、複数操作が必要な状態、短時間のJS演出、実サイト、公式CLI実行比較は未完成。仮の固定待ち時間を本番安定判定に流用しない。

```sh
python tools/cdp_explorer_fixture.py --device pc --output .cache/cdp-poc/explorer-pc
python tools/cdp_explorer_fixture.py --device mobile --output .cache/cdp-poc/explorer-mobile
python -m unittest discover -s tools/tests -p test_web_explore.py -v
```

CDP公式: [DOMSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/), [DOM](https://chromedevtools.github.io/devtools-protocol/tot/DOM/), [CSS](https://chromedevtools.github.io/devtools-protocol/tot/CSS/), [Input](https://chromedevtools.github.io/devtools-protocol/tot/Input/)。snapshotがShadow DOMをflattenすることと、LocatorがすべてのShadow root/Targetに到達できることは別。


### 初回の実測と修正

HEAD `237949858580382e8bae5bf706c8c44c74f8ae11406e567265dcc47b37a1490f` の [実行](https://github.com/DarumaPPAP/DesignMemory/actions/runs/48008148178) : PC 11/11（IDなしのchallengeを含めると11/12）、Mobile 5/6（5/7）。MobileはCDP synthesizeScrollGestureの要求自体は成功したが実scrollYの移動なしでunverified、正式Gate FAIL。PCの2件のunexpected（p71/r93のactivate）はHover時と同じStyle変化であり、Click独自の演出と断定しない。元素材JSON artifact 16143688644。

修正：Mobileはfixture右側の空き領域でCDP Input.dispatchTouchEventの2回の実Swipeを送る。移動量とrevealの状態差分を引き続き必須。IDなしのセマンティックなbutton/a/canvasにはCDP Runtime.callFunctionOnの固定・読取専用関数でlight DOM内のnth-of-typeパスを生成し、再実行時にframe URL・一意性・tagを照合する。任意コードの実行は不可。IDなしchallengeも必須に格上げし、正解表を探索へ渡さない。open shadow内のIDなし、重複ID、同じURLの複数frame、DOM再構成に対する安定Locatorは未解決。fixture固有のSwipe座標は正式Workflowに流用しない。


## 最新PoCの取得能力優先モード
従来の固定イベント・DOM行・候補数・stylesheet数/文字数・CSSセレクタ長/件数等の上限は撤廃した。過去記載は当時の比較条件。明示的な安全範囲と操作タイムアウトは維持。実サイトGraphは既定無制限でfrontierを探索、CIのみ明示した実験期限で未探索を記録する。詳細は [Graph PoC](cdp-state-graph-poc.md)。
