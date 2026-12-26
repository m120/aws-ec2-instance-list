# 📜 変更履歴

このファイルの形式は [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) に、バージョン番号は [Semantic Versioning](https://semver.org/lang/ja/) に従います。

## [2.0.0] - 2026-12-27

> [!WARNING]
> 認証方法と引数が変わりました。移行手順は [README](README.ja.md) を参照してください。

### 💥 破壊的変更

- 認証方法を、アクセスキーを平文で書いたファイルからAWSプロファイルに変更 ([#2])
- 引数を、ファイルパスから1つ以上のプロファイル名に変更 ([#2])
- Python 2のサポートを終了し、Python 3.15以上を必須に変更 ([#2])
- アカウントごとに分かれていた表を1つに統合し、`Profile` 列を追加。`Public_Name` 列はJSONとCSVのみに変更 ([#4])

### ✨ 追加

- JSON、CSV、Markdownで出力する `--format` オプション ([#4])
- 台数の合計と、状態の色分け表示 ([#4])
- インスタンスタイプごとに予約数と稼働数を比較する `--reserved` オプション ([#1], [#3])
- 自動テスト ([#2])
- 英語版のREADME ([#3])
- MITライセンス ([#2])

### 🔄 変更

- AWS SDKをboto2からboto3に移行 ([#2])
- Pythonとuvをmiseで、依存パッケージを `uv.lock` で固定 ([#2])
- READMEを全面的に書き直し ([#2])

### 🐛 修正

- 1つのアカウントで取得に失敗すると、残りのアカウントが表示されない問題 ([#4])
- `Name` タグのないインスタンスがあると異常終了する問題 ([#2])

### 🛡️ セキュリティ

- Lint、テスト、ASHによるセキュリティスキャンをCIに追加 ([#2])
- GitHub Actionsのコミットを `actions.lock` で固定 ([#2])
- Dependabotによる依存関係の更新を追加 ([#2])

## 初版 - 2015-01-21

- 複数のAWSアカウントのEC2インスタンスを一覧表示するスクリプトを公開

[2.0.0]: https://github.com/m120/aws-ec2-instance-list/compare/2d0af2a...v2.0.0
[#1]: https://github.com/m120/aws-ec2-instance-list/issues/1
[#2]: https://github.com/m120/aws-ec2-instance-list/pull/2
[#3]: https://github.com/m120/aws-ec2-instance-list/pull/3
[#4]: https://github.com/m120/aws-ec2-instance-list/pull/4
