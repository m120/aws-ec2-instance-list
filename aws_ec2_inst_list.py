#!/usr/bin/env python3
import argparse
import csv
import json
import os
import sys
from collections import Counter

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from prettytable import PrettyTable, TableStyle

FIELDS = [
    "Profile",
    "Name",
    "Status",
    "Inst_ID",
    "Inst_Type",
    "Private_IPAddr",
    "Global_IPAddr",
    "Public_Name",
]
# Public_NameはIPアドレスから推測でき、表の横幅を大きく広げるため表示しない
TABLE_FIELDS = [field for field in FIELDS if field != "Public_Name"]
RESERVED_FIELDS = ["Profile", "Inst_Type", "Reserved", "Running"]

STATUS_COLORS = {"running": "32", "stopped": "31"}
DEFAULT_STATUS_COLOR = "33"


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


def to_row(profile, instance):
    tags = {tag["Key"]: tag["Value"] for tag in instance.get("Tags", [])}
    return {
        "Profile": profile,
        "Name": tags.get("Name"),
        "Status": instance["State"]["Name"],
        "Inst_ID": instance["InstanceId"],
        "Inst_Type": instance["InstanceType"],
        "Private_IPAddr": instance.get("PrivateIpAddress"),
        "Global_IPAddr": instance.get("PublicIpAddress"),
        "Public_Name": instance.get("PublicDnsName") or None,
    }


def to_reserved_rows(profile, instances, reservations):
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
    return [
        {
            "Profile": profile,
            "Inst_Type": instance_type,
            "Reserved": reserved[instance_type],
            "Running": running[instance_type],
        }
        for instance_type in sorted(reserved | running)
    ]


def collect(profiles, with_reserved):
    rows, reserved_rows, errors = [], [], []
    for profile in profiles:
        try:
            ec2 = boto3.Session(profile_name=profile).client("ec2")
            instances = fetch_instances(ec2)
            rows += sorted(
                (to_row(profile, instance) for instance in instances),
                key=lambda row: row["Name"] or "",
            )
            if with_reserved:
                reserved_rows += to_reserved_rows(
                    profile, instances, fetch_reservations(ec2)
                )
        except (BotoCoreError, ClientError) as error:
            errors.append(f"ERROR: [{profile}] {error}")
    return rows, reserved_rows, errors


def format_status(status, color):
    marker = "●" if status == "running" else "○"
    text = f"{marker} {status}"
    if not color:
        return text
    return f"\033[{STATUS_COLORS.get(status, DEFAULT_STATUS_COLOR)}m{text}\033[0m"


def render_table(fields, rows, style):
    table = PrettyTable(fields)
    table.set_style(style)
    table.align = "l"
    if style is TableStyle.PLAIN_COLUMNS:
        table.left_padding_width = 0
        table.right_padding_width = 3
    for field in ("Reserved", "Running"):
        if field in fields:
            table.align[field] = "r"
    for row in rows:
        table.add_row(["-" if row[field] is None else row[field] for field in fields])
    return table.get_string()


def render_summary(rows):
    counts = Counter(row["Status"] for row in rows)
    details = ", ".join(f"{count} {status}" for status, count in sorted(counts.items()))
    return f"Total: {len(rows)}" + (f" ({details})" if details else "")


def print_text(rows, reserved_rows, style, color=False):
    if style is TableStyle.PLAIN_COLUMNS:
        rows_to_show = [
            row | {"Status": format_status(row["Status"], color)} for row in rows
        ]
    else:
        rows_to_show = rows
    print(render_table(TABLE_FIELDS, rows_to_show, style))
    print(f"\n{render_summary(rows)}")
    if reserved_rows is not None:
        print(f"\n{render_table(RESERVED_FIELDS, reserved_rows, style)}")


def print_json(rows, reserved_rows):
    output = {"instances": rows}
    if reserved_rows is not None:
        output["reserved"] = reserved_rows
    print(json.dumps(output, ensure_ascii=False, indent=2))


def print_csv(rows):
    writer = csv.DictWriter(sys.stdout, FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(
        description="List EC2 instances across AWS profiles."
    )
    parser.add_argument("profiles", nargs="+", metavar="PROFILE")
    parser.add_argument(
        "--format",
        choices=["table", "json", "csv", "markdown"],
        default="table",
        help="output format (default: %(default)s)",
    )
    parser.add_argument(
        "--reserved",
        action="store_true",
        help="also show reserved and running on-demand counts by instance type",
    )
    args = parser.parse_args()
    if args.reserved and args.format == "csv":
        parser.error("--reserved cannot be used with --format csv")

    rows, reserved_rows, errors = collect(args.profiles, args.reserved)
    if not args.reserved:
        reserved_rows = None

    match args.format:
        case "json":
            print_json(rows, reserved_rows)
        case "csv":
            print_csv(rows)
        case "markdown":
            print_text(rows, reserved_rows, TableStyle.MARKDOWN)
        case _:
            color = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
            print_text(rows, reserved_rows, TableStyle.PLAIN_COLUMNS, color)

    if errors:
        sys.exit("\n".join(errors))


if __name__ == "__main__":
    main()
