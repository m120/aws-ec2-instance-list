import sys

import boto3
import pytest
from botocore.stub import Stubber
from moto import mock_aws

import aws_ec2_inst_list


@pytest.fixture
def ec2(tmp_path, monkeypatch):
    # 開発者の実プロファイルや環境変数を読み、本物のAWSに触れるのを防ぐ
    for name in ("AWS_PROFILE", "AWS_REGION", "AWS_DEFAULT_REGION"):
        monkeypatch.delenv(name, raising=False)
    config = tmp_path / "config"
    config.write_text(
        "[profile dev]\n"
        "region = ap-northeast-1\n"
        "aws_access_key_id = testing\n"
        "aws_secret_access_key = testing\n"
        "[profile no-region]\n"
    )
    monkeypatch.setenv("AWS_CONFIG_FILE", str(config))
    monkeypatch.setenv("AWS_SHARED_CREDENTIALS_FILE", str(tmp_path / "credentials"))
    with mock_aws():
        yield boto3.Session(profile_name="dev").client("ec2")


def run_instance(ec2, tags=None):
    image_id = ec2.describe_images()["Images"][0]["ImageId"]
    specs = [{"ResourceType": "instance", "Tags": tags}] if tags else []
    response = ec2.run_instances(
        ImageId=image_id,
        InstanceType="t3.micro",
        MinCount=1,
        MaxCount=1,
        TagSpecifications=specs,
    )
    return response["Instances"][0]["InstanceId"]


def run_cli(monkeypatch, *profiles):
    monkeypatch.setattr(sys, "argv", ["aws_ec2_inst_list.py", *profiles])
    aws_ec2_inst_list.main()


def test_lists_instances_sorted_by_name(ec2, monkeypatch, capsys):
    run_instance(ec2, [{"Key": "Name", "Value": "web02"}])
    run_instance(ec2, [{"Key": "Name", "Value": "web01"}])

    run_cli(monkeypatch, "dev")

    output = capsys.readouterr().out
    assert "[[[ dev ]]]" in output
    assert output.index("web01") < output.index("web02")


def test_lists_instance_without_name_tag(ec2, monkeypatch, capsys):
    instance_id = run_instance(ec2)

    run_cli(monkeypatch, "dev")

    assert instance_id in capsys.readouterr().out


@pytest.mark.parametrize("profile", ["missing", "no-region"])
def test_exits_with_message_on_invalid_profile(ec2, monkeypatch, profile):
    with pytest.raises(SystemExit, match=rf"ERROR: \[{profile}\]"):
        run_cli(monkeypatch, profile)


def test_reserved_table_counts_by_instance_type():
    def instance(instance_type, state="running", **extra):
        return {"InstanceType": instance_type, "State": {"Name": state}, **extra}

    instances = [
        instance("m5.large"),
        instance("m5.large"),
        instance("m5.large", state="stopped"),
        instance("m5.large", InstanceLifecycle="spot"),
        instance("t3.micro"),
    ]
    reservations = [
        {"InstanceType": "m5.large", "InstanceCount": 2},
        {"InstanceType": "m5.large", "InstanceCount": 3},
        {"InstanceType": "c5.large", "InstanceCount": 1},
    ]

    table = aws_ec2_inst_list.render_reserved_table(instances, reservations)

    rows = [line.replace("|", " ").split() for line in table.splitlines()]
    assert [row for row in rows if "." in row[0]] == [
        ["c5.large", "1", "0"],
        ["m5.large", "5", "2"],
        ["t3.micro", "0", "1"],
    ]


def test_reserved_option_requests_only_active_reservations(ec2):
    reservations = [{"InstanceType": "m5.large", "InstanceCount": 2}]
    with Stubber(ec2) as stubber:
        stubber.add_response(
            "describe_reserved_instances",
            {"ReservedInstances": reservations},
            {"Filters": [{"Name": "state", "Values": ["active"]}]},
        )
        assert aws_ec2_inst_list.fetch_reservations(ec2) == reservations


def test_reserved_option_prints_reserved_table(ec2, monkeypatch, capsys):
    run_instance(ec2)
    monkeypatch.setattr(
        aws_ec2_inst_list,
        "fetch_reservations",
        lambda _: [{"InstanceType": "t3.micro", "InstanceCount": 2}],
    )

    run_cli(monkeypatch, "--reserved", "dev")

    assert "Reserved" in capsys.readouterr().out
