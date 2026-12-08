# DevelopmentEvidence

プロジェクト横断の検証結果保管庫。元実験と後付け評価を区別する。Private・PR運用。
- projects/: 検証単位のメタデータと原データ、参照。
- indexes/experiments.jsonl: 検索用索引（manifestから生成）。
- schemas/manifest.schema.json: 初期共通契約。
- tools/reuse.py: 検索、整合性検証、比較資料再生成、Index再生成（Python標準ライブラリ）。

```bash
python tools/reuse.py search OBS
python tools/reuse.py validate
python tools/reuse.py report DV-20261204-001
python tools/reuse.py index
```

初期レコードはDesignMemoryの既存実験。[検証履歴と比較データ](projects/DesignMemory/2026/DV-20261204-001/README.md) に、比較結果の集約JSON（非公開Drive、Hash登録済み）、代表動画3本、27 PR・71 Workflowの履歴を保存。53試行の選択列CSVは既存report CLIとの互換性のため維持。旧保全パックは整理承認まで維持する。

新規登録は projects/<project>/<year>/<id>/manifest.json と関連ファイルを作成し、index と validate を実行してPRを作成する。異なる領域の測定形式は案件ごとに定義する。元データ・失敗結果・制約を保持し、勝手に公開やマージしない。Skill本体は [GlobalSkills](https://github.com/DarumaPPAP/GlobalSkills)。

## 検証キャッシュ（v1）

[仕様・利用方法](docs/verification-cache.md)。既存Evidenceは履歴として再利用し、条件が完全一致する新規実測は期限付き再利用候補として扱う。`tools/cache.py` は検索・照合・登録・検証・無効化・整理候補の列挙に対応。自動削除・自動検証省略なし。
