#!/usr/bin/env python3
import argparse
import sys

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


def fetch_instances(profile):
    ec2 = boto3.Session(profile_name=profile).client("ec2")
    pages = ec2.get_paginator("describe_instances").paginate()
    return [
        instance
        for page in pages
        for reservation in page["Reservations"]
        for instance in reservation["Instances"]
    ]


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


def main():
    parser = argparse.ArgumentParser(
        description="List EC2 instances for each AWS profile."
    )
    parser.add_argument("profiles", nargs="+", metavar="PROFILE")
    args = parser.parse_args()

    for profile in args.profiles:
        try:
            instances = fetch_instances(profile)
        except (BotoCoreError, ClientError) as error:
            sys.exit(f"ERROR: [{profile}] {error}")
        print(f"[[[ {profile} ]]]")
        print(f"{render_table(instances)}\n")


if __name__ == "__main__":
    main()
