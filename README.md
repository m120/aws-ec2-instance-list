# 🖥️ AWS EC2 Instance List

[![CI](https://github.com/m120/aws-ec2-instance-list/actions/workflows/ci.yml/badge.svg)](https://github.com/m120/aws-ec2-instance-list/actions/workflows/ci.yml)
[![ASH](https://github.com/m120/aws-ec2-instance-list/actions/workflows/ash.yml/badge.svg)](https://github.com/m120/aws-ec2-instance-list/actions/workflows/ash.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**English** | [日本語](README.ja.md)

A CLI that lists EC2 instances across multiple AWS accounts, right in your terminal 🐍

```text
Profile      Name              Status      Inst_ID        Inst_Type   Private_IPAddr   Global_IPAddr
production   AP01              ● running   i-1980hori     m1.small    172.31.nn.nnn    54.64.nn.nnn
production   AP02              ● running   i-1213mitsuo   m1.small    172.31.nn.nnn    54.65.nn.nnn
staging      AP1               ● running   i-naomi        m3.medium   172.31.nn.nnn    54.64.nn.nnn
staging      AP2               ● running   i-loveyou      m1.small    172.31.nn.nn     54.64.nn.nnn
staging      AP3               ○ stopped   i-hehehe :-)   m3.medium   172.31.nn.nnn    -
staging      ContorolTower01   ● running   i-everything   t1.micro    172.31.nn.nnn    54.65.nn.nnn
staging      Honeypod01        ● running   i-youre        t1.micro    172.31.nn.nnn    54.238.nn.nnn
staging      ImageAP1          ● running   i-kanamu       m1.small    172.31.nn.nnn    54.65.nn.nnn
staging      ImageAP2          ● running   i-haruya       m1.small    172.31.nn.nnn    54.65.nn.nnn
staging      Launcher01        ○ stopped   i-150120       t1.micro    172.31.nn.nnn    -

Total: 10 (8 running, 2 stopped)
```

## ✨ Features

- 👥 **Multiple accounts** - just list your AWS profiles
- 🔑 **No access key files to manage** - works with IAM Identity Center (SSO) and AssumeRole
- 🧾 **JSON, CSV, and Markdown output** - pipe it into `jq` or open it in a spreadsheet
- 💪 **Keeps going when an account fails** - shows the other results and reports the errors at the end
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

### 🧾 Changing the output format

Use `--format` to choose `table` (default), `json`, `csv`, or `markdown`.

```bash
mise exec -- uv run aws_ec2_inst_list.py --format json production | jq -r '.instances[] | select(.Status == "stopped") | .Name'
```

> [!NOTE]
> The public DNS name (`Public_Name`) is only included in JSON and CSV.

Statuses in the table are colored only when printed to a terminal. Set the `NO_COLOR` environment variable to turn colors off.

### 🚨 When a profile fails

If a profile fails, the CLI still shows the results from the others. It then prints all errors to standard error and exits with code `1`.

### 📊 Comparing reserved and running counts

With `--reserved`, the CLI also shows the number of active Reserved Instances and running On-Demand Instances for each instance type. It can't be combined with `--format csv`.

```bash
mise exec -- uv run aws_ec2_inst_list.py --reserved production
```

```text
Profile      Inst_Type   Reserved   Running
production   d2.xlarge         20        32
production   m3.xlarge         23         5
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
