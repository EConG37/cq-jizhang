"""Verify both ledger routes and continuity with historical rows."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cq-jizhang/scripts"))
from lark_adapter import AGENT_FIELDS as CURRENT_AGENT_FIELDS, normalize_record
from weekly_summary import summarize

AGENT_FIELDS = {role: name.replace("agent", "Agent") for role, name in CURRENT_AGENT_FIELDS.items()}


class AdapterTests(unittest.TestCase):
    def row(self, **fields):
        return {"record_id": "rec1", "日期": "2026-12-05T12:00:00+08:00", "收支类型": ["支出"],
                "图片": [{"file_token": "sample"}], "消费金额 AI": 28.50,
                "花费清单 AI": "午餐", "消费类型 AI": ["饮食"], "金额（Agent）": 22.50,
                "花费项目（Agent）": "面条", "支付方式（Agent）": ["微信零钱"],
                "消费类型（Agent）": ["饮食"], **fields}

    def test_default_and_agent_modes_use_separate_fields(self):
        row = self.row()
        native = normalize_record(row)
        agent = normalize_record(row, mode="agent")
        self.assertEqual(native["fields"]["金额"], 28.5)
        self.assertEqual(native["fields"]["具体花费项目"], "午餐")
        self.assertEqual(agent["fields"]["金额"], 22.5)
        self.assertEqual(agent["fields"]["具体花费项目"], "面条")
        self.assertEqual(agent["fields"]["支付方式"], ["微信零钱"])

    def test_missing_source_value_does_not_borrow_other_route(self):
        normalized = normalize_record(self.row(**{"金额（Agent）": None}), mode="agent")
        self.assertIsNone(normalized["fields"]["金额"])
        self.assertFalse(summarize([normalized], "2026-12-05", 800)["统计完整"])

    def test_current_schema_uses_structured_amount_and_consumption_date(self):
        row = {"record_id": "recCurrent", "消费时间": "2026-12-05T12:00:00+08:00",
               "收支类型": ["支出"], "附件": [{"file_token": "sample"}],
               "花费清单ai": "一段表内生成结果", "消费金额ai": 32,
               "具体花费项目ai": "午餐", "消费类型ai": ["餐饮美食"], "支付方式ai": "微信零钱",
               "金额（agent）": 31, "花费项目（agent）": "面条",
               "消费类型（agent）": ["餐饮美食"], "支付方式（agent）": "银行卡"}
        fields = normalize_record(row)["fields"]
        self.assertEqual(fields["日期"], row["消费时间"])
        self.assertEqual(fields["具体花费项目"], "午餐")
        self.assertEqual(fields["支付方式"], "微信零钱")
        self.assertEqual(summarize([normalize_record(row)], "2026-12-05")["今日支出"], "32.00")
        self.assertEqual(summarize([normalize_record(row, mode="agent")], "2026-12-05")["今日支出"], "31.00")

    def test_verified_field_mapping_uses_exact_label(self):
        targets = {**AGENT_FIELDS, "amount": "金额(agent)"}
        row = self.row(**{"金额(agent)": 30})
        normalized = normalize_record(row, mode="agent", agent_fields=targets)
        self.assertEqual(normalized["fields"]["金额"], 30)

    def test_legacy_without_image_and_native_fields(self):
        row = {"record_id": "recOld", "fields": {"日期": "2026-12-05", "收支类型": "支出",
               "文本内容": "旧记录", "金额": 5, "具体花费项目": "水", "消费类型": ["饮食"]}}
        self.assertEqual(normalize_record(row), normalize_record(row, mode="agent"))
        self.assertEqual(normalize_record(row)["fields"]["金额"], 5)

    def test_manual_income_is_not_part_of_budget_in_either_mode(self):
        income = self.row(record_id="recManual", **{"图片": [], "收支类型": ["收入"], "金额（Agent）": 500})
        for mode, total, balance in (("feishu_ai", "28.50", "771.50"), ("agent", "22.50", "777.50")):
            result = summarize([normalize_record(r, mode=mode) for r in (self.row(), income)], "2026-12-05", 800)
            self.assertEqual(result["本周支出"], total)
            self.assertEqual(result["本周收入"], "500.00")
            self.assertEqual(result["本周剩余额度"], balance)

    def test_ambiguous_direction_remains_pending(self):
        for kind in ([], ["收入", "支出"], ["未知"], None):
            row = normalize_record(self.row(**{"收支类型": kind}))
            self.assertIsNone(row["fields"]["收支类型"])
            self.assertFalse(summarize([row], "2026-12-05", 800)["统计完整"])

    def test_input_has_no_mutation_or_list_alias(self):
        row = self.row()
        before = deepcopy(row)
        normalize_record(row)["fields"]["消费类型"].append("零食")
        self.assertEqual(row, before)

    def test_existing_free_expense_is_counted(self):
        row = normalize_record(self.row(**{"消费金额 AI": 0}))
        result = summarize([row], "2026-12-05", 800)
        self.assertTrue(result["统计完整"])
        self.assertEqual(result["今日支出笔数"], 1)
        self.assertEqual(result["本周支出"], "0.00")

    def test_missing_identity_or_invalid_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            normalize_record({})
        with self.assertRaises(ValueError):
            normalize_record(self.row(), mode="unverified")


if __name__ == "__main__":
    unittest.main()
