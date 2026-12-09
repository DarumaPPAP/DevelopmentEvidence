# State-Flow Graph PoC — 複数状態探索・実サイト限定Smoke

PR #64 の既存検証HEAD `48867ddebec2c21e6dcbf787e5ef05a6d88525e312c5ab485e40b9f4be1ca6e8` を基点に拡張。既存Inspector/Explorerを保持。正式Skill・Library・Capture Plan・録画・予算・依存変更なし。

## 設計
- CDP DOMSnapshotから主Documentの可視Layoutと意味属性を抽出。URL＋順序付き構造/ARIA状態等をhash化。backend ID、連続CSS変化、座標を同一性から除外。二回サンプル不一致・上限超過は未確認。すべての同一見た目/内部状態を識別するものではない。
- BFS。新しいstateから候補を再発見。各edgeは新規browser contextでrootから操作pathを再実行し、各途中state hashを照合。source不一致はunverified。既知stateへの戻り・self-loopと新規stateを区別。depth/state/edge/time上限と未探索候補を記録。時間上限はedge開始前の確認であり、実行中の強制deadlineではない。
- Fixtureの正解は探索後にのみ比較。Menu→Details→Tabの3段階、同一URLの4状態、戻りedge・無変化self-loop・depth上限記録を検証。PC/Mobile独立。fixtureのみ任意の安全な合成buttonをactivateする。
- 実サイトでは事前確認済み公開リンクに限る。学園アイドルマスター Home/system/idol/media/introduction、ブルーアーカイブ Home/news/help のみ。URL allowlistは安全境界であり操作リストではない。外部遷移、query、fragment、download、popup target、任意button、ログイン・入力操作は対象外。GET/HEAD以外、WebSocket、media、非公開IPを拒否。既存public_network DNS確認・独立contextを再利用するがDNS rebinding等への完全なsandboxではない。既存通常画面Gateのrejectのみを利用し、失敗時BLOCKED。目視通常画面承認や保存許可を自動で主張しない。通信制限の影響は検証限界。各端末・サイト5 edge、5 state、深さ2。サイトごとの実行結果を別に保持し、OBSERVED / INCONCLUSIVE / BLOCKEDを区別。未知実サイトのRecallや完全なdesign state同一性は未評価。
- Graph PoCは持続的な画面状態とnavigationが中心。Hover/Canvas/Scrollの単発検出は既存PoCの責務。Graphに短時間演出、視覚差分、iframe/shadow、SPA fragment遷移（実サイト）、複数候補の安全なmenu開閉をまだ組み込まない。IDなしlocatorはlight DOM、再構成には弱い。実サイト同一destinationの候補省略はdesign equivalenceではない。メディアblockは録画品質や通常表示に影響する可能性があり、正式Captureでは使用しない。

## 実行
```sh
python tools/cdp_graph_fixture.py --device pc --output .cache/graph/fixture-pc
python tools/cdp_graph_real.py --site gakuen --device pc --output .cache/graph/gakuen-pc
```
CIはfixture 2条件・実サイト2×2条件を独立jobで実行。実サイトのBLOCKEDもJSONを保存し、job成功をサイト検証PASSと混同しない。検証Artifact期限14日。公式DevTools CLI比較は別課題。

## 初回実測と限定修正

[初回Graph CI](https://github.com/DarumaPPAP/DesignMemory/actions/runs/48015552850) (HEAD `e933efef3987d9904ce96017ded1bc1538f85511919d64ef1c6ce249394fa06f`): Fixture PC/Mobile各4 nodes/9 edges/8 checks PASS。Blue Archive両端末 Home→Help を観測 (2 nodes/1 edge)。学園アイドルマスター両端末はCookie案内未解消でBLOCKED、状態・遷移0。観測した拒否ラベル Reject All は既存 REJECT_LABELS の Reject all と大文字小文字が一致しない。これだけが全原因かは未確定。

PoC側に限り、既存 choose_button のcookieスコープ・一意性・可視性・有効性チェックをそのまま使った完全一致 Reject All の拒否操作を追加。既存capture品質規約のコード変更、同意、強制クリック、DOM改変、正常画面Gate回避は行わない。通信制限・時間上限・他のGateは不変。解消不能なら引き続きBLOCKED。初回結果を上書きしない。


## 状態再現・Locator診断
前回最終実測の学マスPC/Mobile 8 edgeのGraph JSONを回収。7件はsource replay mismatch（実操作前）、PC introduction 1件はLocator.click 3500ms timeout。DOM差分は旧Artifactにないため原因要素は未確定。
診断は同一contextの時間差と新規contextのStrict Hash、順序を無視したmultiset、追加/削除行を分離。raw DOM/本文/非許可URLは保存しない。候補ごとに旧Locatorの解決、実DOMから再発見した別経路のactionability trial、hit test、href一意性/同一要素判定を記録。許可済み公開リンクに限り、live pathから実際に遷移してready・安定Stateを検証する。Strict replay mismatchの回避を成功に数えない。Graph本体は変更せず、別実験のOBSERVEDとして記録。最大4 destination・各2 path、既存通信制限とGate維持。前回の失敗と新規診断を比較するが別時点のWeb状態であり完全な対照ではない。


## State Identity / Interaction Gate 修正実験
基点 `d635ad352a93ffdacc33d513e65acbcc6692ab0dbf094c32c585cf5e4074bdca`。前回実測: 学マスの8/8新規contextで a#footer_link のhref hashだけが変化、13/13 actionability trialでpointer_intercepted。旧Locatorは8/8解決済み。原因を一括してLocator不良としない。
- Evidence keyは従来の順序付き構造Hashを保存。Semantic keyは全行のタグ/ID/role/href/ARIA/disabled/pointer/type/順序を保持し、学マスの明示指定・一意な a#footer_link の外部HTTPS query/fragmentのみ正規化。scheme/host/pathは不変条件、内部リンク・重複ID・その他の属性は正規化しない。除外したhrefとcanonicalのHashを記録。URL構造が異なる場合は引き続きBLOCKED。探索範囲内の再現用であり、デザイン同一性を意味しない。サイト固有実験、汎用ルールではない。
- Locatorは元DOM pathのidentity照合、必要時同一の公開href・landmark・label/id/title hashの一意な候補へ再解決。曖昧なら停止。label hashは厳密なAccessible Name計算ではない。Header/Footer等の別経路は保存し、5 edgeの既存上限内で各destinationを優先。State、Locator、trial、入力、期待URL、ready、Stateを別々に検証。
- pointer遮蔽診断は対象中心のelementsFromPoint、祖先、position/z-index/opacity/pointerEvents、media readiness。trialが自然に操作可能になるまで待つ（3500ms、強制クリック・DOM操作なし）。恒久遮蔽はFAIL。Fixtureのみ合成OverlayとDOM変更を使って負の対照を検証。
- 学マスのfixed-blockedとfixed-mediaは同一修正コード・端末・URL/edge/state/time上限、同じpublic HTTPS/GET HEAD/DNS/WSガード。後者だけ通常media要求を許可し、各context8要求まで、取得元hostを記録。録画/本文保存なし、厳密なネットワークbyte上限や完全なsandboxではない。各条件1試行、ライブサイト変動の交絡あり。媒体の有無と遮蔽の相関を確認し、因果を断定するには追加反復が必要。既存production Skill/CLI/Libraryは変更しない。
- Fixtureは従来の4状態・9遷移に加えて、恒久遮蔽拒否、自然消失、限定fallback、曖昧拒否、Semantic signatureのnegative cases。実サイトは観測成功と未確認を区別。旧実測は固定HEADとActionsに保持。


### 第1修正の実測と観測に基づく限定修正
[第1修正CI](https://github.com/DarumaPPAP/DesignMemory/actions/runs/48019543816)、HEAD `c1295958125db100b2891bc124fd72b38d388c788f0a45ddb6533c99260a32e8`。学マスのSemantic normalizationは0件、State不一致がPC各条件4/5、Mobile各条件5/5。PC各1件はActionabilityに到達するがpointer_intercepted。Hit Stackで `.modal__bg.js-modal-close` と `.modal__inner.js-show` (fixed, z-index 99999) が前面を占める。Media遮断でvideo readyState=0/error=4、許可でreadyState=4/error=null/paused=falseになっても同じ遮蔽。Mediaだけでの改善なし。Blue Archive両端末とFixture回帰は成功。
- 公開HomeのHTMLを確認（2026-12-08）：a#footer_link.footer-chara__link のhrefは同origin /idol/ume/ 等のフッターキャラクター詳細ページで、旧外部query仮説は不適合。学マスの明示policyで一意なIDと厳密な同origin /idol/<slug>/ family、かつallowlist外の場合のみsemantic replay用に正規化する。元hrefはEvidence Hashに残す。キャラクター表示の違いをデザイン同一性と主張せず、将来詳細探索対象に入れば除外禁止。外部queryルールは実サイトpolicyから外す。
- 同HTMLの `.modal__inner.js-show` に #modal_box のキャラクター告知画像と `a.modal__close.js-modal-close` の CLOSE が存在。画像alt（プロデュース開始）、画像の公式origin/path、単一close、同ページhref、formなしを確認して通常click、非表示を確認して既存readyを再実行する。別内容や曖昧なmodalはBLOCKED。Cookie consent/age gate回避なし。サイト専用実験、一般化やProduction採用は別判断。
- 同じPC/Mobile、edge/state/time/Media予算で再検証。追加fixtureで既知告知close、未知modal拒否とcharacter familyのnegative casesを確認。


## 取得能力優先モード（ユーザー指示）
現行PoCから固定件数制限を撤廃。CDP受信イベント400件、DOM行300/6000、64候補要素・32操作、20 CSS/200000文字、24 Graph候補、3/2深度・16/5状態・36/5 edge、href候補16、Media要求8、診断差分12行・4遷移先・各2候補、Hit Stack・祖先・Mediaの件数切捨てを削除。Graphは探索frontierが尽きるまで、任意の実験用deadlineは指定された時だけ適用。旧Media遮断方式は明示比較モードだけに残す。新規既定は通常Media読み込み。Graphには初期および全edgeの購読済み正規化イベント、開始index、error/countを保存。購読していないCDP domainや正規化前の全ペイロードを保存するものではない。個人情報/秘密除去、許可範囲、公開HTTPS GET/HEAD、WebSocket制限、正常UI、曖昧Locator拒否、通信/操作タイムアウト、完全性Gateは維持。CI実サイトだけは明示180秒の試験期限を設け、未探索を報告（edge開始時チェックで強制停止ではない）。旧結果の各上限は当時の履歴。正式Capture/Record/Analysis Skillの既存保存契約は変更しない。定量的な最適化は後から実測で判断。Fixture最深状態の残り4 edgeも検証する。未実装の汎用CSS parser、closed shadow/OOPIF/複数frame、Motion統合は別課題。


## 品質改善 P0/P1 — reportの固定、失敗経路保存、遷移待機
基点 `4531f8a30fbdd5a2b21be67835cfff92153100743c5b2c2e3bed7239c3dcbf0d`（前回計測: 学マスPC 8/17、Mobile 11/15、保存上限drop 0、11 state mismatch、2 execution context destroyed、失敗3経路で証跡なし、Mobile 1 reportで件数差1）。
- Inspector.report は取得時点のイベント/エラー/Capabilityをコピーし、同じイベント列から集計を算出。Context終了以後のcallbackは当該観測区間外と明示。購読イベント数の上限は設けない。初期・各edge・open_path内部失敗からも終了直前のreportを保存。Inspector生成前の失敗はnot_started。replay step、失敗stage、cleanup errorも保存。
- real navigation は通常入力1回の後、期待URLとDOMContentLoadedを明示的に待つ。ready/state observation中のnavigation context消失のみ、期限内で読み取りを再試行する。Click再送、force、goto代用なし。安定観測は連続2回一致を維持し、最大8秒の通常ready待機内で観測する。全取得能力の上限ではなく操作/安定待機のtimeout。実サイトCIの明示180秒期限は既存のまま。
- State mismatch時は期待/実測の選択属性行の差分全件（hash、tag、href分類、footer_linkの既知IDのみ）、正規化記録、途中stateを保存。新規contextでrootが違う場合に中間操作を実行しない。Semantic判定基準を緩めない。State再現率そのものの改善はこの診断結果次第であり、未確認のfooter例外は追加しない。
- 独立合成fixtureで700ms遅延navigation、途中replay失敗、root readiness失敗を注入し、成功・失敗のイベント整合性と失敗edge非確定を検証。単体でreport後callback・属性差分を検証。既存PC/Mobile fixture・実サイトを再実行。Motion統合・未知実サイトは後続P2。正式Skill、Library、main変更なし。


## P2 — MotionのGraph統合とDiscovery候補出力（PoC）
基点 `2eeabceb9ad476d963487f846e3b8e05cb39168a0515d051f52430cdebb85973`。独立規約PR [#65](https://github.com/DarumaPPAP/DesignMemory/pull/65) は未Merge、実装は検証PR #64のみ。新しいLibrary構造・正式Schema・Plan承認なし。
- 初期と通常activate edgeの購読Animationイベントを元reportのindex範囲で参照。実操作と時間的に関連する観測であり、因果・見た目・録画PTSを断定しない。失敗edgeも区別して保持。
- opt-in active_motion: 持続的State探索後、各Stateから既存許可済み候補のPC Hoverおよびスクロール可能ページの1 viewport gestureを独立経路再現で観測する。realはallowlist済みanchorのみ、Mobileは自然CDP touch入力、任意click・DOM改変なし。準備スクロールとidle対照を分離、有限サンプルのComputed Style/疑似要素差分とAnimation event、leaveを記録。スクロール量のみは演出としない。瞬間的Motion・scroll offsetを永続Stateにしない。Graphの主Documentのみ、既存全候補を保持、明示CI期限時は未実施数を別に報告。全ページscroll・全CSS hover・Canvas・OOPIF・視覚差分の統合は未完。
- Discovery候補は正規化された同じ対象/同じcanonicalで異なるhref hashが実観測された場合、Motion観測、State差分を別分類。State差分のみはEngineering issue、デザイン候補はundetermined。自動の作者意図・ランダム確率・デザイン価値確定なし。graph.jsonの構造化候補とMarkdownのdesign-discovery-log.mdを同一作業領域に出す。人間によるDispositionと実素材取得・Material Gateは未実施。PR #65の正式運用への完全適合や自動Capture Plan生成は別工程。
- Fixtureは同一URL内のMenu開閉と、その後に発見されるHover、初回・Click Animation、PC/Mobile scroll、無変化hover、証跡整合性を判定。単体でvariant/engineeringの分離とイベント区間を検証。実サイトは学マス既存navigation優先・passive evidence、ブルアカのみactive motionを追加。同じ既存CI時間予算。実サイトのRecallは未評価。

追加の検証強化：scrollの単なる移動ではなく、初期viewport外に配置した対象のopacity差分を独立Fixtureで確認。変更行の前後Computed Style・匿名化IDを保存し、観測不能がある場合はFixtureをFAILとする。Markdown handoffにはgraph.jsonの実SHA-256を記録。active motion未実行時のfrontierはnullとする。


## P2追加 — 未知サイトとRoot拡張探索
基点 `cb4c126ce6a18c470ae5c47757eabbd1e56a3736cadf2ea78eb3569c1b7b1110`。前回Graph CI 48047599565全success。Motion Fixture PC11/11・Mobile10/10。ブルアカ実サイト4 Motion probeはno_change_observed、学マスはPC7/18・Mobile11/16のedge確定（ライブ変動、各1試行）。
- 新規検証対象は鳴潮 https://wutheringwaves.kurogames.com/jp/main とゼンレスゾーンゼロ https://zenless.hoyoverse.com/ja-jp/main （mobileは公式 /m/ja-jp/main）。既存の厳格な許可パス、公開HTTPS GET/HEAD、WebSocket拒否・通常画面Gateを共通適用。専用の正規化/告知回避ルールは追加しない。query/fragment、未知パス、実サイトの任意button activationは未対応。
- --expanded-scan はrootの独立再現Contextで通常Wheel/Touchを繰り返し、実viewportごとの可視要素・候補、初発見scroll位置、bottom/no_progress/deadlineを記録。全件保持。PCはCSSOMの単純hover selector・cursor/transition・semanticから非リンクも候補化、通常hover後に新規可視候補・target style・Animation eventを保持。原本のDOM/CSS改変なし、任意clickなし。新規候補の再帰的操作経路の確定は未実装。候補抽出はmain DOM・center hit testのみ、CSSOM不可/複雑selector数を記録。連続画素・横/内部scroll・iframe/shadowは未対応。
- root scan優先で既存180s CI試験期限を共有。navigation/hover未実施を報告、試験期限は通常CLI既定ではない。新サイトの結果はsmokeでありRecall/全サイト網羅の保証ではない。独立Fixtureで遅延表示候補・非リンクhover・新規子要素・任意activationなしをPC/Mobileで検証。Discovery候補へ拡張hoverを引き継ぐ。正式Skill/Library/依存/予算変更なし。


## 未知サイトの入口改善・Fragment・子Hover探索
基点 `97dbed8f91558cfccdf5285864871acfec792d3f207e3f30dd4d840aafaf8941`。前回 [CI 48049992322](https://github.com/DarumaPPAP/DesignMemory/actions/runs/48049992322) 全successだが、新規サイト4条件は探索前BLOCKED（鳴潮PC Cookie「確認」、Mobile URL outside scope、ゼンゼロ両端末 Cookie「OK」）。拡張Fixture PC8/8・Mobile7/7、学マス12/14・13/13、ブルアカ各1/1。
- 既存AGENTS/CaptureのCookie専用auto（拒否・必須のみ優先、既存grace、同じchoose_button scope・protectedText）を新規2サイトの使い捨てContextで使用。確認・Reject Allを正確なlabelとして扱う。一般のOK/確認、年齢/規約/認証への同意はしない。未解決ならBLOCKED、cookie結果・URL shape（query/fragment値・外部pathなし）を記録。鳴潮Mobileは公式同host /m/jp/mainを開始候補として明示。実端末のredirect先は前回未記録であり、この変更で一致したとはまだ断定しない。
- 既存のsafe_urlは基底pathと完全一致したfragmentの両方が許可集合にある場合だけ通過させる。鳴潮で事前指定されたmain/news/resonators/lore/regionsを明示。任意query・未知fragment・外部origin・任意ボタンは禁止のまま。Fixtureで通常のsame-document anchor navigation、CDPイベント、未許可fragment拒否、Cookie拒否優先と保護dialogの非操作を検証。
- Hover後の新規可視候補はselectorが初出のものとし、同じ要素のclass変化と区別。既存Hoverの子孫かつ現在のhit領域内だけを親のhover状態を保ちながら通常hoverで再帰観測。path・前後style・event index・子候補を保存。親状態が消失した場合はunverified、別領域/portalは未探索理由を保存。CI期限以外の固定件数/深さ制限なし。独立Contextでの再現、任意click、浮遊menuの再帰操作、一般SPA queryは未実装。正式Skill/Library/main不変。


## 未知サイト探索の改善 — Geometryと固定viewportの観測
- 基点 `d03165fe932bf8b451458d85d7a4590615340ee03590fdb26604eb91e80ec557`。CI 48051497723 全10 job成功。鳴潮PCは1 viewport・59 newly visible・12 nested hover observed、Mobileは2 state/1 edge。ゼンゼロPCは7 viewport・152候補・35 hover observed・12 unverified・56未展開子候補。Mobileの独立scanはgeometry安定待ちtimeout。
- 鳴潮・ゼンゼロのexpanded scanで正式Captureの全document geometry同一性を探索readinessから分離。URL・viewport・cookie/notice・loader・font・visible image等の既存gateと連続eligible sampleを維持。geometry sampleを保存。状態semantic hashの連続照合、通常入力のactionability、通信・許可path制約は維持。正式Capture変更なし。
- 最初から1 viewportの場合、通常wheel/touchを1回観測し、idle対照と可視構造差分・イベント区間を保存。scrollTopが変化しない場合は網羅済みにしない。未知custom scrollingの全状態・URL遷移・再帰探索を保証しない。
- 独立PC/Mobile fixtureで固定viewportのwheel/touchによるpanel出現と未完了表示、単体で動的geometryとmodal拒否・構造signatureを検証する。実サイト再計測前に成功と断定しない。portal/sibling hover、任意button/SPA query、nested scroll、iframe/shadow、画素状態識別は残る。正式Skill・Library・保存予算・依存変更なし。
- 根拠: [Playwright actionability](https://playwright.dev/python/docs/actionability)、[MDN wheel event](https://developer.mozilla.org/en-US/docs/Web/API/Element/wheel_event)、[Crawljax](https://github.com/crawljax/crawljax/)。

### 非子孫Hoverの自然遷移（追加PoC）
- Hoverで出現するDOM非子孫（portal/sibling）を、同一Contextで一意・同一性・現在viewportのhit test・source hover確認後に通常Hoverする。sourceが自然に外れる場合は同時Hoverと区別し、targetが消失/不明ならunverified。兄弟候補の再試行は観測済みselectorとidentityの自然なHover再現のみ。失敗時もイベント区間を保存。別Contextでの厳密再現、任意Click、強制入力は未対応。
- PC fixtureに永続表示される兄弟portalを追加し、source hover解除とtargetのstyle変化を検証。MobileはHoverしない。従来子孫fixture、固定viewport fixtureは維持。固定viewportのidle inventoryも保存する。expanded scanを明示した場合の探索readinessをサイト共通にする。
- 未知のサイトでのRecallやデザイン価値、全Portal遷移の完全性は保証しない。正式Capture/Library/Skill変更なし。最新CI実測は未確認。

### 再試行で判明した独立Contextの不安定性
- CI 48053807099（00a54bde）ではゼンゼロMobileのroot scanが5 viewport/86候補を観測したが、次のCI 48054329352（e5e9c7a2）の同条件では初期node確定後、独立scan Contextが探索readiness timeout（insufficient consecutive eligible samples）。一度の成功を再現性の証明にしない。
- expanded scanを、検証済み初期Contextのnode確定直後に実行する。初期CDP evidenceはscan入力前にsnapshotとして固定し、scan evidenceと開始event indexを別保存。scanはgraph node/edgeを追加しない。graph edgeとmotion replayはこれまで通り独立Context・厳密semantic key・通常入力を維持する。独立scan時の二重読み込みを削除するが、初期readinessやURL制約は緩めない。失敗したreadiness sampleもblocker/geometry/content別フラグとして保存する。
- fixtureではverified root key、initial evidence凍結、scan evidenceの範囲を追加検証。実サイトの再試行で再現性を確認する。正式Capture・Library・Skillに変更なし。実サイト動的変化・全状態探索・別Context再現成功は保証しない。
