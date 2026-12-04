# DesignMemory 録画検証証跡（DV-20261204-001）

## 保存先
- [原本保管フォルダ（非公開Drive）](https://drive.google.com/drive/folders/1J4dV7bwvVREFSh5azPx2IRcOZnfz-QoV)
- [発表資料（Google Slides）](https://docs.google.com/presentation/d/14kaAcjbnCxYWe-B2qo1Ctz5WDL3XdNkGisJbnmzveJ8/edit)
- [保全索引](archive-index.json)：Artifact ID、Drive ID、SHA-256、分割順序、状態。
- [Workflow索引](workflow-inventory.json)：27 PR、71実行、56 Artifact の対応。
- `source-pr/`：27 PRのファイル差分・コメント。PR本文・固定HEAD・baseはWorkflow索引に保存。
- `workflow-jobs/`：71実行と再試行前1件のJob一覧。
- `workflow-logs/`：106件の取得済みJobログ、4件のskip記録（batch JSON）。
- `metrics-selected.csv`：53試行の主要数値。原本の全列はローカルZIP内。

## 復元
1. archive-index.jsonから対象IDを探し、Driveで該当ファイルをダウンロードする。分割はorder順。
2. 分割パートをバイナリ結合する。元ZIPおよび各パートのSHA-256とサイズを照合する。
3. ZIPのCRCを検査した後に展開する。元動画を再エンコードしない。
4. PR番号→Workflow ID→Artifact ID→Drive IDの順で根拠を検索する。

## 保全検証
現存する対象56 Artifact（911,610,747 bytes）のGitHub digestとDrive SHA-256を照合。56 ZIPのCRC検査済み。初期を含む10件と分割5件はDriveから再取得・復元済み。ローカルZIP 270,175,727 bytesも9パートから復元し、SHA-256一致、382 ZIPエントリ・67 MP4、CRC PASS。PR #40の差分欠落9ファイルはArtifact内のGit SHA-256 blob ID照合済み。残41 Artifactの独立再取得は未実施。原本と派生プレイヤー動画は区別する。

## DesignMemory整理のGate
- 移管PRをレビューしてmainに反映する。GitHubの索引と非公開Driveは両方必要。
- 検証専用の未Merge PR #43–49、#52–54、#56–61はClose候補。#55のSkill変更、#62の開発メモ、正式登録・正式分析は対象外。
- Closeとブランチ削除は分離する。ブランチ、元PR履歴、Actionsの手動削除は完全な独立復元・ユーザー承認まで行わない。
- 元実験の判断、条件、失敗結果を変更しない。追加分析は別記録とする。
- 既に消失済みの実行、全リポジトリGit履歴の複製、全41件の独立再ダウンロードは本Gate未達。
