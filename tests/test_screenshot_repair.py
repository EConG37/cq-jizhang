"""Validate offline patch guards with synthetic screenshot proposals."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cq-jizhang/scripts"))
from screenshot_repair import AGENT_FIELDS as CURRENT_AGENT_FIELDS, attachment_fingerprint, plan_repair

AGENT_FIELDS = {role: name.replace("agent", "Agent") for role, name in CURRENT_AGENT_FIELDS.items()}


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.fields = {name: None for name in AGENT_FIELDS.values()}
        self.fields.update({
            "图片": [{"file_token": "sample_image", "type": "image/png", "url": "temporary-url"}],
            "收支类型": ["支出"], "日期": "2026-12-05", "消费金额 AI": 88.50,
            "花费清单 AI": "表内生成值", "文本内容": "旧列中的其他数字 99 元",
        })
        self.record = {"record_id": "rec1", "fields": self.fields}
        self.proposal = {
            "record_id": "rec1", "attachment_sha256": attachment_fingerprint(self.fields["图片"]),
            "decision": "ready", "amount": "28.50", "project": "午餐", "payment": "微信零钱",
            "category": "饮食", "reason": "单笔实付",
            "evidence": {"amount": "实付 ¥28.50", "project": "午餐套餐",
                         "payment": "支付方式：微信零钱", "category": "午餐套餐"},
        }
        self.options = {"payment": {"微信零钱"}, "category": {"饮食"}}

    def plan(self, **kwargs):
        return plan_repair(self.record, self.proposal, mode=kwargs.pop("mode", "agent"),
                           field_options=kwargs.pop("field_options", self.options), **kwargs)

    def test_default_mode_never_writes(self):
        self.assertEqual(plan_repair(self.record, self.proposal)["status"], "disabled")
        self.assertEqual(self.plan(mode="feishu_ai")["fields"], {})

    def test_current_schema_uses_attachment_and_writes_text_payment(self):
        self.fields["附件"] = self.fields.pop("图片")
        for role, previous in AGENT_FIELDS.items():
            self.fields[CURRENT_AGENT_FIELDS[role]] = self.fields.pop(previous)
        self.proposal["category"] = "餐饮美食"
        result = self.plan(field_options={"payment": None, "category": {"餐饮美食"}})
        self.assertEqual(result["fields"], {
            "金额（agent）": 28.5, "花费项目（agent）": "午餐",
            "支付方式（agent）": "微信零钱", "消费类型（agent）": ["餐饮美食"],
        })

    def test_full_update_only_uses_agent_columns(self):
        before = deepcopy(self.record)
        result = self.plan()
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["fields"], {
            "金额（Agent）": 28.5, "花费项目（Agent）": "午餐",
            "支付方式（Agent）": ["微信零钱"], "消费类型（Agent）": ["饮食"],
        })
        self.assertEqual(self.record, before)

    def test_existing_values_zero_and_retry(self):
        self.fields["金额（Agent）"] = 0
        self.fields["花费项目（Agent）"] = "手填项目"
        keys = self.plan()["fields"]
        self.assertEqual(set(keys), {"支付方式（Agent）", "消费类型（Agent）"})
        self.fields.update(keys)
        self.assertEqual(self.plan()["status"], "complete")

    def test_partial_when_payment_not_visible(self):
        del self.proposal["payment"]
        result = self.plan()
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("支付方式（Agent）", result["fields"])
        self.assertEqual(result["fields"]["金额（Agent）"], 28.5)

    def test_absent_non_image_or_multiple_attachments_do_not_use_old_text(self):
        for value in ([], [{"file_token": "not-an-image", "type": "application/pdf"}],
                      [{"file_token": "one"}, {"file_token": "two"}]):
            with self.subTest(value=value):
                self.fields["图片"] = value
                self.assertEqual(self.plan()["status"], "pending")
                self.assertEqual(self.plan()["fields"], {})

    def test_replaced_attachment_invalidates_old_proposal(self):
        self.fields["图片"][0]["file_token"] = "new-file"
        self.assertEqual(self.plan()["status"], "stale")

    def test_rotating_url_preserves_fingerprint(self):
        self.fields["图片"][0]["url"] = "new-temporary-url"
        self.assertEqual(self.plan()["status"], "ready")

    def test_other_record_invalidates_proposal(self):
        self.proposal["record_id"] = "rec2"
        self.assertEqual(self.plan()["status"], "stale")

    def test_money_does_not_use_legacy_text_or_native_amount(self):
        for bad in ("88.50", "99", "2.5", True, "NaN", "28.501", "-28.5"):
            with self.subTest(bad=bad):
                self.proposal["amount"] = bad
                self.assertEqual(self.plan()["fields"], {})

    def test_formatted_amount_is_valid(self):
        self.proposal["amount"] = "1028.50"
        self.proposal["evidence"]["amount"] = "实付 ￥１,０２８.５０"
        self.assertEqual(self.plan()["fields"]["金额（Agent）"], 1028.5)

    def test_ambiguous_screenshot_is_pending(self):
        self.proposal["decision"] = "pending"
        self.assertEqual(self.plan()["fields"], {})

    def test_existing_invalid_amount_is_preserved(self):
        self.fields["金额（Agent）"] = "未知"
        self.assertEqual(self.plan()["fields"], {})

    def test_unknown_options_and_missing_field_type_do_not_write(self):
        self.assertEqual(self.plan(field_options={"category": {"饮食"}})["fields"], {})
        self.proposal["payment"] = "未知选项"
        self.assertEqual(self.plan()["fields"], {})

    def test_text_fields_are_not_wrapped_in_arrays(self):
        result = self.plan(field_options={"payment": None, "category": None})
        self.assertEqual(result["fields"]["支付方式（Agent）"], "微信零钱")
        self.assertEqual(result["fields"]["消费类型（Agent）"], "饮食")

    def test_verified_label_variants_and_no_ai_target(self):
        targets = {**AGENT_FIELDS, "project": "具体花费项目 (agent)"}
        self.fields[targets["project"]] = None
        self.assertIn(targets["project"], self.plan(targets=targets)["fields"])
        self.assertEqual(self.plan(targets={**targets, "amount": "消费金额 AI"})["fields"], {})

    def test_missing_projected_agent_column_is_pending(self):
        del self.fields["支付方式（Agent）"]
        self.assertEqual(self.plan()["status"], "pending")

    def test_income_only_fills_amount_and_project(self):
        self.fields["收支类型"] = "收入"
        self.assertEqual(set(self.plan()["fields"]), {"金额（Agent）", "花费项目（Agent）"})

    def test_unknown_direction_blocks_write(self):
        self.fields["收支类型"] = None
        self.assertEqual(self.plan()["fields"], {})


if __name__ == "__main__":
    unittest.main()
