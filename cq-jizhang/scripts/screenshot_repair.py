"""Build a minimal Agent-column update from a verified screenshot proposal."""
import hashlib
import json
import math
import re
import unicodedata
from decimal import Decimal, InvalidOperation

from lark_adapter import AGENT_FIELDS, ATTACHMENT_FIELD, blank

AMOUNT_PATTERN = re.compile(r"(?<![\d.,-])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?(?![\d.,])")


def attachment_fingerprint(attachments):
    """Accept exactly one image attachment. Use stable identity, not signed URLs."""
    if not isinstance(attachments, list) or len(attachments) != 1:
        return None
    item = attachments[0]
    if not isinstance(item, dict):
        return None
    token = item.get("file_token")
    mime = item.get("type") or item.get("mime_type")
    if not isinstance(token, str) or not token.strip():
        return None
    if mime and (not isinstance(mime, str) or not mime.lower().startswith("image/")):
        return None
    return hashlib.sha256(json.dumps([token]).encode("utf-8")).hexdigest()


def _label(name):
    return "".join(unicodedata.normalize("NFKC", name).casefold().split())


def _agent_targets_valid(targets):
    if not isinstance(targets, dict) or targets.keys() != AGENT_FIELDS.keys():
        return False
    if any(not isinstance(name, str) for name in targets.values()):
        return False
    for role, name in targets.items():
        allowed = {_label(AGENT_FIELDS[role])}
        if role == "project":
            allowed.add(_label("具体花费项目（Agent）"))
        if _label(name) not in allowed:
            return False
    return True


def _money(value):
    if isinstance(value, bool):
        raise ValueError("invalid amount")
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or amount < 0 or amount != amount.quantize(Decimal("0.01")):
            raise ValueError("invalid amount")
        number = float(amount)
        if not math.isfinite(number) or Decimal(str(number)) != amount:
            raise ValueError("unsafe amount precision")
    except InvalidOperation:
        raise ValueError("invalid amount") from None
    return amount, number


def plan_repair(record, proposal, *, mode="feishu_ai", field_options=None,
                targets=None, attachment_field=None):
    """Check fresh readback and build updates. The caller verifies field types and writes."""
    def result(status, reason, fields=None):
        return {"status": status, "record_id": record.get("record_id"),
                "reason": reason, "fields": fields or {}}

    if mode != "agent":
        return result("disabled", "Agent extraction must be explicitly enabled")
    fields = record.get("fields")
    if not record.get("record_id") or not isinstance(fields, dict):
        return result("pending", "record identity or fields missing")
    if attachment_field is None:
        attachment_field = ATTACHMENT_FIELD if ATTACHMENT_FIELD in fields else "图片"
    if targets is None:
        targets = {role: name if name in fields else name.replace("agent", "Agent")
                   for role, name in AGENT_FIELDS.items()}
    if not _agent_targets_valid(targets) or attachment_field in targets.values():
        return result("pending", "verify the four dedicated Agent columns")
    fingerprint = attachment_fingerprint(fields.get(attachment_field))
    if not fingerprint:
        return result("pending", "exactly one readable screenshot attachment is required")
    kind = fields.get("收支类型")
    if kind not in ("支出", "收入", ["支出"], ["收入"]):
        return result("pending", "income/expense type needs review")
    roles = ("amount", "project") if kind in ("收入", ["收入"]) else AGENT_FIELDS
    if any(targets[role] not in fields for role in roles):
        return result("pending", "Agent columns missing from readback")
    amount = fields[targets["amount"]]
    if not blank(amount):
        try:
            _money(amount)
        except ValueError:
            return result("pending", "existing nonblank amount invalid; preserve it")
    missing = [role for role in roles if blank(fields[targets[role]])]
    if not missing:
        return result("complete", "Agent or manually entered values already present")
    if not isinstance(proposal, dict) or proposal.get("decision") != "ready":
        return result("pending", "screenshot ambiguous or unavailable")
    if proposal.get("record_id") != record["record_id"] or proposal.get("attachment_sha256") != fingerprint:
        return result("stale", "record or attachment changed; discard proposal")

    evidence = proposal.get("evidence")
    reason = proposal.get("reason")
    if not isinstance(evidence, dict) or not isinstance(reason, str) or not reason.strip():
        return result("pending", "visible screenshot evidence and rationale are required")

    patch = {}
    for role in missing:
        value = proposal.get(role)
        if blank(value):
            continue
        quote = evidence.get(role)
        if not isinstance(quote, str) or not quote.strip():
            return result("pending", f"missing visible evidence for {role}")
        if role == "amount":
            try:
                parsed, value = _money(value)
            except ValueError:
                return result("pending", "invalid proposed amount")
            quote = unicodedata.normalize("NFKC", quote)
            if not any(Decimal(token.replace(",", "")) == parsed for token in AMOUNT_PATTERN.findall(quote)):
                return result("pending", "amount does not match digits in visible evidence")
        else:
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > 120:
                return result("pending", f"invalid {role} text")
            value = value.strip()
            if role in ("payment", "category"):
                if not isinstance(field_options, dict) or role not in field_options:
                    return result("pending", f"verify the current {role} field type and options")
                options = field_options[role]
                if options is not None:
                    if not isinstance(options, (list, tuple, set, frozenset)) or value not in options:
                        return result("pending", f"{role} is not an existing select option")
                    value = [value]
        patch[targets[role]] = value
    if not patch:
        return result("pending", "no missing field had enough screenshot evidence")
    status = "ready" if len(patch) == len(missing) else "partial"
    return result(status, "patch only still-empty Agent fields supported by the screenshot", patch)
