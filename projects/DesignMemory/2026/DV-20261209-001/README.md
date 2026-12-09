# State Explorer 検証履歴

ID: DV-20261209-001 / 2026-12-09 / DesignMemory

**元実験の判定はCOMPLETE（修正後Goal）。登録判断はCONDITIONAL：PoC合格・Capture Plan設計へ移行可能、正式統合は未完了。**

## 保管
- [非公開Driveフォルダ](https://drive.google.com/drive/folders/1SEZo8BAf9D9AeiAYvj0-pkP4r70l3_7U)
- [圧縮証跡](https://drive.google.com/file/d/1uI34T5H_eytDWp9ua6Oy_Z_P6_TKNplw/view?usp=drivesdk)：53 ZIP、198メンバー参照、190一意、2,762,633 bytes。展開メンバーSHA-256で重複照合、CRC・サイズ・全内容Hashを復元照合済み。元ZIP外装は復元対象外。
- [構造化比較](https://drive.google.com/file/d/13HRVK86_IRDXsTHaNz2GrpCXdHgO3xHI/view?usp=drivesdk)：75 Graph、14 Oracle、36 Fixture JSON。元結果と後付け集計を区別。
- [報告スライド](https://docs.google.com/presentation/d/1m1MjjAgHqXByQPYT50nU-EmVh39fYHS5/edit?usp=drivesdk)、Markdown報告書は同じDriveフォルダ。
- [Manifest](manifest.json)・[89 Workflow履歴](workflow-history.json)・[元ソースファイル一覧](source-files.json)・[元検証資料](history/state-explorer-validation.md)。元PRの歴史資料を無改変で保存し、現行能力と旧記述の混在は履歴として扱う。

## 実測
| 条件 | 結果 |
|---|---|
| 最終Graph Fixture | PC 87/87、Mobile 82/82（合計169/169） |
| 最終Graph CI | 37/37 Job成功 |
| 最終実サイト等35 after条件 | OBSERVED 17、INCONCLUSIVE 14、BLOCKED 4 |
| GOV.UK Holdout PC/Mobile | 0/4 → 4/4、各独立Replay確認。25/26確定操作、27/26期限未実行 |
| APG Tabs | PC/Mobile 各4/4 |
| USWDS Accordion | 標準PC/Mobile 各5/5 |
| three.js Animation | PC/Mobile BLOCKED（Readiness） |

出典：最終HEAD 5319aafa03e54a7acf0e9d22f2254d0390b50179dba82c99d7d1b46bf6be4510、[Graph CI](https://github.com/DarumaPPAP/DesignMemory/actions/runs/48215561882)、[Inspector](https://github.com/DarumaPPAP/DesignMemory/actions/runs/48215562047)、[Validator](https://github.com/DarumaPPAP/DesignMemory/actions/runs/48215561984)。比較JSONの artifact / run_id / path / member_sha256 から原本へ追跡可能。

## 制約・整理
最終38件と代表過去15件を保存。全89 Workflowの生ログ・全過去Artifactは保全対象外。未退避分は削除しない。#64は検証専用でMergeしない。元ソース固定HEAD・#65規約・正式Libraryを保護する。登録PR承認後に削除範囲を照合する。正式統合では任意サイト設定、現行/履歴資料分離、Oracle評価Gateを扱う。
