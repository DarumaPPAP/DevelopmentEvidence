# DesignMemory 録画検証証跡（DV-20261204-001）

## 比較結果の正本（最小保全方式）

- [recording-benchmark.json](https://drive.google.com/file/d/1EzjbAWz4-cemckeV4Fe3V_DZa_5ar-qI/view?usp=drivesdk)：57元ZIP由来の計測JSON・CSV・NDJSON・Markdown 415参照（412固有オブジェクト）を1ファイルに集約。ローカル53試行のCSV全列を含む。5,103,091 bytes、SHA-256 `9c1fd407e51c015475c024b2c71f92d8fc84f63d5a6e0dbb4a88923d6162cb9b`。
- [発表資料（Google Slides）](https://docs.google.com/presentation/d/14kaAcjbnCxYWe-B2qo1Ctz5WDL3XdNkGisJbnmzveJ8/edit) と参照動画3本は維持（合計8,898,270 bytes）。比較JSONとの合計は14,001,361 bytes。これは最小保全へ移行した場合の対象容量であり、現在のDrive使用量ではない。
- JSONには元パス・出典Archive ID・元SHA-256を収録。元データの判定を変更しない。画像・動画・生ログは収録しないため、その他の録画を用いた再分析は将来の削除後には不可。GitHubのPR・Workflow・Job履歴と生ログは残している。
- 旧31パックと旧ZIP・分割片の永久削除は未実施。以下は既存の詳細保全記録と復元手順であり、削除承認まで利用可能な補助資料。

## 詳細保全の記録（重複排除済み）

- [重複排除索引](compact-index.json)：元ZIPの出典、パック名・Drive ID・SHA-256・サイズ。
- [メンバー索引（非公開Drive）](https://drive.google.com/file/d/1m57OQDsg6306TQBQDZQSLD-uOWvv3GZt/view?usp=drivesdk)：元のパスとSHA-256から保存パックを検索。
- [原本保管フォルダ（非公開Drive）](https://drive.google.com/drive/folders/1J4dV7bwvVREFSh5azPx2IRcOZnfz-QoV)
- [発表資料（Google Slides）](https://docs.google.com/presentation/d/14kaAcjbnCxYWe-B2qo1Ctz5WDL3XdNkGisJbnmzveJ8/edit)
- [Workflow索引](workflow-inventory.json)：27 PR、71実行、56 Artifactの対応。
- source-pr/、workflow-jobs/、workflow-logs/：検証履歴・実行情報・106件のログ。
- metrics-selected.csv：53試行の主要数値。元CSV全列は保管パックに含む。

## 容量・保全

元57 ZIP（56 Artifact＋ローカル原本）の1,181,786,474 bytesから、31パックと2索引の941,828,421 bytesに削減（239,958,053 bytes、約20.3%）。1,898ファイルのうち同一内容479参照を1つの原本へ統合し、元動画を保持した視聴用派生MP4 30件は再生成対象に変更。独立撮影画像、全計測値、固有の元録画、失敗証跡、発表資料が直接参照する動画は削除対象外。

元ZIPのSHA-256は出典として保持する。旧ZIP外装のバイト同一復元と派生MP4の元バイト再現は対象外。元メンバーのSHA-256を保持し、旧パスへの復元が可能。派生動画は保存された scripts/measure.py の viewing 処理から生成できる。生成バイトの完全一致は保証しない。

## 復元

このディレクトリの compact-index.json とDriveの member-index.json を取得する。
```bash
python tools/restore_evidence.py list --index compact-index.json --manifest member-index.json
python tools/restore_evidence.py plan --index compact-index.json --manifest member-index.json --source 15722281088
python tools/restore_evidence.py restore --index compact-index.json --manifest member-index.json --source 15722281088 --packs-dir ./downloaded-packs --output ./restored
python tools/restore_evidence.py verify --index compact-index.json --manifest member-index.json --packs-dir ./downloaded-packs
```
リポジトリルートから実行する場合は --index に実ファイルパスを指定。planで出る必要パックだけを取得すればよい。--pathで元メンバーを個別指定できる。ローカル検証のsource IDは local。全パックのダウンロードは全件verify時のみ必要。

## 確認結果

57元ZIPのサイズ・SHA-256と旧索引を照合。31パック全1,389原本のCRC/SHA-256、Drive側パックのSHA-256一致。Drive再取得5パックを用いてPR #37初回録画22ファイル、ローカルGPU L4 Trial 01の復元・SHA-256一致。全31パックの独立再取得までは実施していない。

archive-index.json・artifacts-batch-*.jsonの旧ZIP参照は履歴であり、現在の取得先ではない。旧ZIP・分割片70件（1,181,786,474 bytes）は新パック照合後にゴミ箱へ移動済み。通常フォルダには残っていない。永久削除は未実施で、ゴミ箱内は容量を消費するため、実割当の削減には対象70件の永久削除が必要。

## DesignMemory整理のGate

移管PRのレビュー・Merge後、検証専用PR #43–49、#52–54、#56–61のCloseを検討。#55/#62、正式登録・分析は対象外。ブランチ、元PR履歴、Actionsの不可逆削除は独立復元確認・承認まで行わない。元の測定値・判断は変更しない。
