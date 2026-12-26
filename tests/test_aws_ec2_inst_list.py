import csv
import io
import json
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
    assert output.index("web01") < output.index("web02")
    assert "Total: 2 (2 running)" in output
    assert "\033[" not in output


def test_lists_instance_without_name_tag(ec2, monkeypatch, capsys):
    instance_id = run_instance(ec2)

    run_cli(monkeypatch, "dev")

    assert instance_id in capsys.readouterr().out


@pytest.mark.parametrize("profile", ["missing", "no-region"])
def test_continues_after_failed_profile(ec2, monkeypatch, capsys, profile):
    instance_id = run_instance(ec2)

    with pytest.raises(SystemExit, match=rf"ERROR: \[{profile}\]"):
        run_cli(monkeypatch, profile, "dev")

    assert instance_id in capsys.readouterr().out


def test_json_format(ec2, monkeypatch, capsys):
    instance_id = run_instance(ec2, [{"Key": "Name", "Value": "踏み台"}])

    run_cli(monkeypatch, "--format", "json", "dev")

    output = json.loads(capsys.readouterr().out)
    assert output.keys() == {"instances"}
    [row] = output["instances"]
    assert (row["Profile"], row["Name"]) == ("dev", "踏み台")
    assert (row["Inst_ID"], row["Status"]) == (instance_id, "running")


def test_csv_format(ec2, monkeypatch, capsys):
    instance_id = run_instance(ec2, [{"Key": "Name", "Value": "web,01"}])

    run_cli(monkeypatch, "--format", "csv", "dev")

    [row] = csv.DictReader(io.StringIO(capsys.readouterr().out))
    assert (row["Name"], row["Inst_ID"]) == ("web,01", instance_id)


def test_markdown_format(ec2, monkeypatch, capsys):
    run_instance(ec2, [{"Key": "Name", "Value": "web01"}])

    run_cli(monkeypatch, "--format", "markdown", "dev")

    header, separator, row = capsys.readouterr().out.splitlines()[:3]
    assert header.startswith("| Profile")
    assert set(separator) <= set("|:- ")
    assert "web01" in row


def test_csv_format_rejects_reserved(monkeypatch):
    with pytest.raises(SystemExit) as error:
        run_cli(monkeypatch, "--format", "csv", "--reserved", "dev")
    assert error.value.code == 2


def test_status_is_colored_only_when_requested():
    assert aws_ec2_inst_list.format_status("running", color=False) == "● running"
    assert "\033[31m" in aws_ec2_inst_list.format_status("stopped", color=True)


def test_reserved_rows_count_by_instance_type():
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

    rows = aws_ec2_inst_list.to_reserved_rows("dev", instances, reservations)

    assert [tuple(row.values()) for row in rows] == [
        ("dev", "c5.large", 1, 0),
        ("dev", "m5.large", 5, 2),
        ("dev", "t3.micro", 0, 1),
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

    run_cli(monkeypatch, "--reserved", "--format", "json", "dev")
    assert json.loads(capsys.readouterr().out)["reserved"] == [
        {"Profile": "dev", "Inst_Type": "t3.micro", "Reserved": 2, "Running": 1}
    ]
