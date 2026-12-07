# 検証結果キャッシュ（v1）

目的は再実行の無駄を減らすこと。検証結果・失敗知見の永続保管と、現在の条件での検証省略可否を分離する。既存の retrospective レコードは履歴として検索できるが、Hitに昇格させない。

## Identity

identity.json は repository（owner/name）、scope（検証対象・目的・ケースの一意な識別子）、target_commit、baseline_commit、environment_sha256、inputs_sha256、contract_sha256、harness_sha256、external_state_sha256 の9項目。コミットは40/64桁、各Hashは64桁の小文字hex。環境、入力、契約、測定コードと依存関係、外部状態について実測・固定した記録のSHA-256を使う。曖昧な値・未取得・ダミーHashで埋めない。外部状態が変動し固定できない場合は履歴のみ。値の生成元（設定、バージョン、条件、時刻）も結果内に残す。JSONキー順のみ正規化し、同義語・環境差・コミット差を推測して吸収しない。

## 登録・取得

既存manifest、構造化結果JSON/CSV/JSONLと必要な証拠を登録した上で、cache.jsonを生成する。

```json
{
  "schema_version": 1,
  "identity": "ここを実際のidentityオブジェクトに置換",
  "observed_at": "実測日時（タイムゾーン必須）",
  "valid_until": "有効期限（タイムゾーン必須）",
  "execution_status": "PASS または FAIL",
  "result_file": "result.json",
  "files": [
    {"path": "manifest.json", "sha256": "実ファイルのSHA-256"},
    {"path": "result.json", "sha256": "実ファイルのSHA-256"}
  ]
}
```

上は構造説明用で、そのまま登録不可。manifest・結果ファイル・既存metricsおよび必要な根拠を同ディレクトリ内の相対パスで列挙する。元結果は変更しない。実測日から最大30日をv1の安全上限とする（案件に応じて短く設定）。期限を自動延長しない。PASS/FAILは実行状態でありADOPT/REJECTと別。

```bash
python tools/cache.py search OBS
python tools/cache.py lookup identity.json
python tools/cache.py register DV-YYYYMMDD-NNN cache-input.json
python tools/cache.py validate
python tools/cache.py invalidate DV-YYYYMMDD-NNN --reason "測定条件が変更された"
python tools/cache.py prune
```

HIT_CANDIDATEは一致かつ有効な候補であり、検証省略の許可ではない。必須再検証、ユーザーの再計測要求、実機確認、独立反復、変動する性能測定を省略しない。複数一致はREVIEW_REQUIRED、期限切れ・無効化・破損・不一致はMISS。FAILも知見として参照できるが現在の合否を自動確定しない。登録・無効化はPR運用、上書き不可。pruneは候補一覧のみ、削除しない。関連しない変更であってもv1はコミット差をHitにしない。比較・影響評価は人間またはAgentが別途実施する。

## 保存方針

- 検証単位で構造化された比較結果（条件、全試行の値、失敗理由、判断、制約、出典）を原則1ファイルに集約する。
- 代表的で再利用目的が明確な動画・画像だけを必要に応じて長期保管。中間生成物、重複ファイル、派生データ、全ZIPの長期保管を既定にしない。
- 生ログは重要なエラーと再現情報を結果へ転記し、必要期間のみ一時保管。証明に不可欠な生データ・監査要件は例外。保存・削除の根拠と失われる再分析能力を明示する。
- 既存データの移行・削除はこの機能の導入と分離し、統合結果を検証して承認後に実施する。外部媒体はこのCLIで取得・存在保証しない。必須証跡が外部で未確認なら候補を採用しない。

## 評価

CIで厳密一致、Identity各項目変更、履歴、期限、無効化、改変・欠落、複数候補、FAIL、上書き防止、パス制約を検証。実際のAgent運用で削減された再検証時間・誤Hit・再利用率・保存容量・Tokenを計測する。現時点で効果の実測はない。
