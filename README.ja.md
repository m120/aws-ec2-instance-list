# 🖥️ AWS EC2 Instance List

[![CI](https://github.com/m120/aws-ec2-instance-list/actions/workflows/ci.yml/badge.svg)](https://github.com/m120/aws-ec2-instance-list/actions/workflows/ci.yml)
[![ASH](https://github.com/m120/aws-ec2-instance-list/actions/workflows/ash.yml/badge.svg)](https://github.com/m120/aws-ec2-instance-list/actions/workflows/ash.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | **日本語**

複数のAWSアカウントのEC2インスタンスを、ターミナルでまとめて一覧表示するCLIです 🐍

```text
[[[ production ]]]
+--------+-----------------+------------------+----------------+-----------+-------------+---------------------------------------------------------+
|  Name  |  Global_IPAddr  |  Private_IPAddr  |    Inst_ID     |   Status  |  Inst_Type  |  Public_Name                                            |
+--------+-----------------+------------------+----------------+-----------+-------------+---------------------------------------------------------+
|  AP01  |  54.64.nn.nnn   |  172.31.nn.nnn   |   i-1980hori   |  running  |  m1.small   |  ec2-54-64-nn-nnn.ap-northeast-1.compute.amazonaws.com  |
|  AP02  |  54.65.nn.nnn   |  172.31.nn.nnn   |  i-1213mitsuo  |  running  |  m1.small   |  ec2-54-65-nn-nnn.ap-northeast-1.compute.amazonaws.com  |
+--------+-----------------+------------------+----------------+-----------+-------------+---------------------------------------------------------+

[[[ staging ]]]
+-------------------+-----------------+------------------+----------------+-----------+-------------+---------------------------------------------------------+
|  Name             |  Global_IPAddr  |  Private_IPAddr  |    Inst_ID     |   Status  |  Inst_Type  |  Public_Name                                            |
+-------------------+-----------------+------------------+----------------+-----------+-------------+---------------------------------------------------------+
|  AP1              |  54.64.nn.nnn   |  172.31.nn.nnn   |    i-naomi     |  running  |  m3.medium  |  ec2-54-64-nn-nnn.ap-northeast-1.compute.amazonaws.com  |
|  AP2              |  54.64.nn.nnn   |  172.31.nn.nn    |   i-loveyou    |  running  |  m1.small   |  ec2-54-64-nn-nnn.ap-northeast-1.compute.amazonaws.com  |
|  AP3              |  None           |  172.31.nn.nnn   |  i-hehehe :-)  |  stopped  |  m3.medium  |                                                         |
|  ContorolTower01  |  54.65.nn.nnn   |  172.31.nn.nnn   |  i-everything  |  running  |  t1.micro   |  ec2-54-65-nn-nnn.ap-northeast-1.compute.amazonaws.com  |
|  Honeypod01       |  54.238.nn.nnn  |  172.31.nn.nnn   |    i-youre     |  running  |  t1.micro   |  ec2-54-238-nn-nn.ap-northeast-1.compute.amazonaws.com  |
|  ImageAP1         |  54.65.nn.nnn   |  172.31.nn.nnn   |    i-kanamu    |  running  |  m1.small   |  ec2-54-65-nn-nnn.ap-northeast-1.compute.amazonaws.com  |
|  ImageAP2         |  54.65.nn.nnn   |  172.31.nn.nnn   |    i-haruya    |  running  |  m1.small   |  ec2-54-65-nn-nnn.ap-northeast-1.compute.amazonaws.com  |
|  Launcher01       |  None           |  172.31.nn.nnn   |    i-150120    |  stopped  |  t1.micro   |                                                         |
+-------------------+-----------------+------------------+----------------+-----------+-------------+---------------------------------------------------------+
```

## ✨ 特徴

- 👥 **複数アカウント対応** - AWSプロファイルを並べるだけ
- 🔑 **アクセスキーのファイル管理が不要** - IAM Identity Center（SSO）やAssumeRoleに対応
- 📊 **リザーブドインスタンスの過不足を確認** - インスタンスタイプごとに予約数と稼働数を集計
- 👀 **読み取りのみ** - 使うAPIは `ec2:DescribeInstances` と `ec2:DescribeReservedInstances` だけ

## 🚀 セットアップ

> [!NOTE]
> Pythonとuvは[mise](https://mise.jdx.dev/)が用意します。個別のインストールは不要です。

```bash
git clone https://github.com/m120/aws-ec2-instance-list.git
cd aws-ec2-instance-list
mise trust
mise install
mise run setup
```

## 🔐 AWSプロファイルの準備

`~/.aws/config` に、表示したいアカウントのプロファイルを用意します。

```bash
aws configure sso --profile production
```

> [!IMPORTANT]
> プロファイルには `region` の設定が必要です。複数のリージョンを見たい場合は、リージョンごとにプロファイルを作成してください。

<details>
<summary>📜 必要なIAMポリシー</summary>

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:DescribeInstances",
        "ec2:DescribeReservedInstances"
      ],
      "Resource": "*"
    }
  ]
}
```

`ec2:DescribeReservedInstances` は `--reserved` を使う場合だけ必要です。

</details>

## 📖 使い方

```bash
aws sso login --profile production
mise exec -- uv run aws_ec2_inst_list.py production staging
```

> [!TIP]
> 環境変数 `AWS_DEFAULT_REGION` を設定すると、プロファイルの `region` より優先されます。

### 📊 予約数と稼働数の比較

`--reserved` を付けると、有効なリザーブドインスタンスの数と、稼働中のオンデマンドインスタンスの数をインスタンスタイプごとに表示します。

```bash
mise exec -- uv run aws_ec2_inst_list.py --reserved production
```

```text
+-------------+------------+-----------+
|  Inst_Type  |  Reserved  |  Running  |
+-------------+------------+-----------+
|  d2.xlarge  |        20  |       32  |
|  m3.xlarge  |        23  |        5  |
+-------------+------------+-----------+
```

> [!NOTE]
> スポットインスタンスは `Running` に含みません。サイズの柔軟性やSavings Plansは考慮しない、単純な台数の比較です。

## ⚠️ 旧バージョンからの移行

> [!WARNING]
> `awsconf.txt` のようにアクセスキーを平文で書いたファイルは、v2.0.0から使えません。

1. 👤 ファイルの各行に対応するAWSプロファイルを作成する
2. 🔄 引数をファイルパスからプロファイル名に変更する
3. 🗑️ ファイルに書いていたアクセスキーをIAMで無効化し、ファイルを削除する

## 🛠️ 開発

| コマンド | 内容 |
| --- | --- |
| `mise run lint` | 🔍 Lintとフォーマットの確認 |
| `mise run fmt` | 🧹 自動整形 |
| `mise run test` | 🧪 テスト（AWSには接続しません） |
| `mise run ash` | 🛡️ [ASH](https://github.com/awslabs/automated-security-helper)によるセキュリティスキャン（要Docker） |

### 🔒 GitHub Actionsのロック

Actionのコミットは `.github/workflows/actions.lock` で固定しています。ワークフローの `uses:` を変更したら、ロックファイルも更新してください。

```bash
gh extension install github/gh-actions-lock
gh actions-lock
```

> [!CAUTION]
> `actions.lock` は手で編集しないでください。CIの検証で失敗します。

## 📄 ライセンス

[MIT License](LICENSE)

---

*I am a Python noob :-)* 🐣
