"""Adapt CLI/HTTP ledger rows to the weekly summary's field names."""
from copy import deepcopy

LEGACY_FIELDS = {"amount": "金额", "project": "具体花费项目", "category": "消费类型", "payment": "支付方式"}
ATTACHMENT_FIELD = "附件"
DATE_FIELD = "消费时间"
NATIVE_FIELDS = {
    "amount": "消费金额ai", "project": "具体花费项目ai",
    "category": "消费类型ai", "payment": "支付方式ai",
}
AGENT_FIELDS = {
    "amount": "金额（agent）", "project": "花费项目（agent）",
    "category": "消费类型（agent）", "payment": "支付方式（agent）",
}
EARLY_IMAGE_AI_FIELDS = {
    "amount": "消费金额 AI", "project": "花费清单 AI",
    "category": "消费类型 AI", "payment": "支付方式 AI",
}
CANONICAL = LEGACY_FIELDS


def normalize_record(row, *, mode="feishu_ai", attachment_field=None,
                     date_field=None, native_fields=None, agent_fields=None):
    """Choose one result source per row. The caller supplies verified column labels."""
    if mode not in ("feishu_ai", "agent"):
        raise ValueError("Unknown extraction mode")
    if not isinstance(row, dict) or not isinstance(row.get("record_id"), str) or not row["record_id"]:
        raise ValueError("Missing record_id")
    source = row.get("fields", row)
    if not isinstance(source, dict):
        raise ValueError("Invalid record fields")
    if attachment_field is None:
        attachment_field = ATTACHMENT_FIELD if ATTACHMENT_FIELD in source else "图片"
    if date_field is None:
        date_field = DATE_FIELD if DATE_FIELD in source else "日期"
    if native_fields is None:
        native_fields = NATIVE_FIELDS if NATIVE_FIELDS["amount"] in source else EARLY_IMAGE_AI_FIELDS
    if agent_fields is None:
        agent_fields = {role: name if name in source else name.replace("agent", "Agent")
                        for role, name in AGENT_FIELDS.items()}
    native = native_fields
    agent = agent_fields
    columns = {"feishu_ai": native, "agent": agent}
    kind = source.get("收支类型")
    if isinstance(kind, list):
        kind = kind[0] if len(kind) == 1 else None
    if kind not in ("收入", "支出"):
        kind = None
    fields = {"日期": source.get(date_field), "收支类型": kind}
    if "币种" in source:
        fields["币种"] = source["币种"]

    if source.get(attachment_field):
        mapping = columns[mode]
    elif not blank(source.get(agent.get("amount"))):
        mapping = agent
    elif not blank(source.get(LEGACY_FIELDS["amount"])):
        # Pre-migration rows and manually entered legacy records still count.
        mapping = LEGACY_FIELDS
    elif not blank(source.get(native.get("amount"))):
        # A historical result can survive a missing or removed attachment.
        mapping = native
    elif any(not blank(source.get(name)) for name in agent.values()):
        mapping = agent
    else:
        mapping = LEGACY_FIELDS
    fields.update({name: source.get(mapping.get(role)) for role, name in CANONICAL.items()})
    return {"record_id": row["record_id"], "fields": deepcopy(fields)}


def blank(value):
    return value is None or value == [] or (isinstance(value, str) and not value.strip())
