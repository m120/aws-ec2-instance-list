# 🖥️ AWS EC2 Instance List

[![CI](https://github.com/m120/aws-ec2-instance-list/actions/workflows/ci.yml/badge.svg)](https://github.com/m120/aws-ec2-instance-list/actions/workflows/ci.yml)
[![ASH](https://github.com/m120/aws-ec2-instance-list/actions/workflows/ash.yml/badge.svg)](https://github.com/m120/aws-ec2-instance-list/actions/workflows/ash.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**English** | [日本語](README.ja.md)

A CLI that lists EC2 instances across multiple AWS accounts, right in your terminal 🐍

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

## ✨ Features

- 👥 **Multiple accounts** - just list your AWS profiles
- 🔑 **No access key files to manage** - works with IAM Identity Center (SSO) and AssumeRole
- 📊 **Reserved Instance coverage** - compares reserved and running counts by instance type
- 👀 **Read-only** - only calls `ec2:DescribeInstances` and `ec2:DescribeReservedInstances`

## 🚀 Setup

> [!NOTE]
> [mise](https://mise.jdx.dev/) provides Python and uv, so you don't need to install them separately.

```bash
git clone https://github.com/m120/aws-ec2-instance-list.git
cd aws-ec2-instance-list
mise trust
mise install
mise run setup
```

## 🔐 Preparing AWS profiles

Add a profile to `~/.aws/config` for each account you want to list.

```bash
aws configure sso --profile production
```

> [!IMPORTANT]
> Each profile needs a `region`. To list several regions, create one profile per region.

<details>
<summary>📜 Required IAM policy</summary>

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

`ec2:DescribeReservedInstances` is only needed when you use `--reserved`.

</details>

## 📖 Usage

```bash
aws sso login --profile production
mise exec -- uv run aws_ec2_inst_list.py production staging
```

> [!TIP]
> If the `AWS_DEFAULT_REGION` environment variable is set, it takes precedence over the profile's `region`.

### 📊 Comparing reserved and running counts

With `--reserved`, the CLI also shows the number of active Reserved Instances and running On-Demand Instances for each instance type.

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
> `Running` excludes Spot Instances. This is a plain count comparison that ignores instance size flexibility and Savings Plans.

## ⚠️ Migrating from the old version

> [!WARNING]
> Files with plaintext access keys, such as `awsconf.txt`, are no longer supported as of v2.0.0.

1. 👤 Create an AWS profile for each line in the file
2. 🔄 Pass profile names instead of the file path
3. 🗑️ Deactivate the access keys from the file in IAM, then delete the file

## 🛠️ Development

| Command | Description |
| --- | --- |
| `mise run lint` | 🔍 Check linting and formatting |
| `mise run fmt` | 🧹 Format the code |
| `mise run test` | 🧪 Run the tests (never connects to AWS) |
| `mise run ash` | 🛡️ Run a security scan with [ASH](https://github.com/awslabs/automated-security-helper) (requires Docker) |

### 🔒 Locking GitHub Actions

Action commits are pinned in `.github/workflows/actions.lock`. When you change a `uses:` line in a workflow, update the lockfile too.

```bash
gh extension install github/gh-actions-lock
gh actions-lock
```

> [!CAUTION]
> Don't edit `actions.lock` by hand. The CI check will fail.

## 📄 License

[MIT License](LICENSE)

---

*I am a Python noob :-)* 🐣
