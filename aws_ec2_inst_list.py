#!/usr/bin/env python3
import argparse
import sys
from collections import Counter

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from prettytable import PrettyTable

FIELDS = [
    "Name",
    "Global_IPAddr",
    "Private_IPAddr",
    "Inst_ID",
    "Status",
    "Inst_Type",
    "Public_Name",
]


def fetch_instances(ec2):
    pages = ec2.get_paginator("describe_instances").paginate()
    return [
        instance
        for page in pages
        for reservation in page["Reservations"]
        for instance in reservation["Instances"]
    ]


def fetch_reservations(ec2):
    response = ec2.describe_reserved_instances(
        Filters=[{"Name": "state", "Values": ["active"]}]
    )
    return response["ReservedInstances"]


def to_row(instance):
    tags = {tag["Key"]: tag["Value"] for tag in instance.get("Tags", [])}
    return [
        tags.get("Name", ""),
        instance.get("PublicIpAddress"),
        instance.get("PrivateIpAddress"),
        instance["InstanceId"],
        instance["State"]["Name"],
        instance["InstanceType"],
        instance.get("PublicDnsName", ""),
    ]


def render_table(instances):
    table = PrettyTable(FIELDS, padding_width=2, sortby="Name")
    for field in FIELDS:
        if field not in ("Inst_ID", "Status"):
            table.align[field] = "l"
    table.add_rows([to_row(instance) for instance in instances])
    return table.get_string()


def render_reserved_table(instances, reservations):
    reserved = Counter()
    for reservation in reservations:
        reserved[reservation["InstanceType"]] += reservation["InstanceCount"]
    # InstanceLifecycleが付くのはスポットなど、リザーブドの割引対象外のインスタンス
    running = Counter(
        instance["InstanceType"]
        for instance in instances
        if instance["State"]["Name"] == "running"
        and "InstanceLifecycle" not in instance
    )
    table = PrettyTable(["Inst_Type", "Reserved", "Running"], padding_width=2)
    table.align = "r"
    table.align["Inst_Type"] = "l"
    for instance_type in sorted(reserved | running):
        table.add_row([instance_type, reserved[instance_type], running[instance_type]])
    return table.get_string()


def main():
    parser = argparse.ArgumentParser(
        description="List EC2 instances for each AWS profile."
    )
    parser.add_argument("profiles", nargs="+", metavar="PROFILE")
    parser.add_argument(
        "--reserved",
        action="store_true",
        help="also show reserved and running on-demand counts by instance type",
    )
    args = parser.parse_args()

    for profile in args.profiles:
        try:
            ec2 = boto3.Session(profile_name=profile).client("ec2")
            instances = fetch_instances(ec2)
            reservations = fetch_reservations(ec2) if args.reserved else []
        except (BotoCoreError, ClientError) as error:
            sys.exit(f"ERROR: [{profile}] {error}")
        print(f"[[[ {profile} ]]]")
        print(f"{render_table(instances)}\n")
        if args.reserved:
            print(f"{render_reserved_table(instances, reservations)}\n")


if __name__ == "__main__":
    main()
