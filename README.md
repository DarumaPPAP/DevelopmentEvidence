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

初期レコードはDesignMemoryの既存実験。53試行の主要測定値を選択列CSVで保存。元CSV全列、ZIP全メンバーのSHA一覧、動画本体はGitHub未登録。元ZIPは既存のChatGPTライブラリにあり、長期取得可能性は未確認。永続URIとSHA-256を登録するまでは完全保存と扱わない。

新規登録は projects/<project>/<year>/<id>/manifest.json と関連ファイルを作成し、index と validate を実行してPRを作成する。異なる領域の測定形式は案件ごとに定義する。元データ・失敗結果・制約を保持し、勝手に公開やマージしない。Skill本体は [GlobalSkills](https://github.com/DarumaPPAP/GlobalSkills)。

## 検証キャッシュ（v1）

[仕様・利用方法](docs/verification-cache.md)。既存Evidenceは履歴として再利用し、条件が完全一致する新規実測は期限付き再利用候補として扱う。`tools/cache.py` は検索・照合・登録・検証・無効化・整理候補の列挙に対応。自動削除・自動検証省略なし。
