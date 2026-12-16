
"""Service tạo hợp đồng từ template tĩnh; không dùng LLM và không lưu DB."""

import calendar
import math
import re
from datetime import date
from pathlib import Path
from typing import Any

from app.schemas.contract import (
    ContractField,
    ContractFieldOption,
    ContractTemplate,
    GenerateContractRequest,
    GenerateContractResponse,
)


class ContractService:
    """Validate dữ liệu và render bản nháp hợp đồng."""

    TEMPLATE_DIR = Path(__file__).resolve().parents[2] / "templates"
    LABOR_TEMPLATE_ID = "tpl_labor_basic"
    LEASE_TEMPLATE_ID = "tpl_lease_basic"

    def __init__(self, db=None):
        # Giữ tham số db để tương thích với API hiện tại.
        # Generate chỉ validate/render, tuyệt đối không tạo session hoặc ghi DB.
        self.db = db

    @classmethod
    def _labor_fields(cls) -> list[ContractField]:
        return [
            ContractField(
                key="employer_name",
                label="Employer Name",
                type="text",
                required=True,
                max_length=255,
            ),
            ContractField(
                key="employer_address",
                label="Employer Address",
                type="textarea",
                required=True,
                max_length=1000,
            ),
            ContractField(
                key="employer_phone",
                label="Employer Phone Number",
                type="text",
                required=False,
                max_length=20,
            ),
            ContractField(
                key="employer_representative",
                label="Employer Representative",
                type="text",
                required=True,
                max_length=255,
            ),
            ContractField(
                key="employer_representative_title",
                label="Representative Position",
                type="text",
                required=True,
                max_length=255,
            ),
            ContractField(
                key="employee_name",
                label="Employee Full Name",
                type="text",
                required=True,
                max_length=255,
            ),
            ContractField(
                key="employee_dob",
                label="Date of Birth",
                type="date",
                required=True,
            ),
            ContractField(
                key="employee_gender",
                label="Gender",
                type="select",
                required=True,
                options=[
                    ContractFieldOption(value="male", label="Male"),
                    ContractFieldOption(value="female", label="Female"),
                    ContractFieldOption(value="other", label="Other"),
                ],
            ),
            ContractField(
                key="employee_address",
                label="Employee Address",
                type="textarea",
                required=True,
                max_length=1000,
            ),
            ContractField(
                key="employee_phone",
                label="Employee Phone Number",
                type="text",
                required=False,
                max_length=20,
            ),
            ContractField(
                key="employee_id_number",
                label="Personal ID Number",
                type="text",
                required=True,
                max_length=32,
            ),
            ContractField(
                key="job_title",
                label="Job Title",
                type="text",
                required=True,
                max_length=255,
            ),
            ContractField(
                key="job_description",
                label="Job Description",
                type="textarea",
                required=True,
                max_length=3000,
            ),
            ContractField(
                key="work_location",
                label="Work Location",
                type="textarea",
                required=True,
                max_length=1500,
            ),
            ContractField(
                key="contract_term",
                label="Contract Term",
                type="select",
                required=True,
                options=[
                    ContractFieldOption(
                        value="fixed",
                        label="Fixed Term",
                    ),
                    ContractFieldOption(
                        value="indefinite",
                        label="Indefinite Term",
                    ),
                ],
            ),
            ContractField(
                key="start_date",
                label="Start Date",
                type="date",
                required=True,
            ),
            ContractField(
                key="end_date",
                label="End Date",
                type="date",
                required=False,
            ),
            ContractField(
                key="probation_days",
                label="Probation Period (Days)",
                type="number",
                required=False,
                min=1,
            ),
            ContractField(
                key="salary",
                label="Monthly Salary (VND)",
                type="number",
                required=True,
                min=0,
            ),
            ContractField(
                key="salary_payment_method",
                label="Salary Payment Method",
                type="select",
                required=True,
                options=[
                    ContractFieldOption(value="cash", label="Cash"),
                    ContractFieldOption(
                        value="bank_transfer",
                        label="Bank Transfer",
                    ),
                ],
            ),
            ContractField(
                key="salary_payment_period",
                label="Salary Payment Schedule",
                type="select_or_text",
                required=True,
                max_length=100,
                options=[
                    ContractFieldOption(
                        value="month",
                        label="Monthly",
                    ),
                    ContractFieldOption(
                        value="week",
                        label="Weekly",
                    ),
                    ContractFieldOption(
                        value="day",
                        label="Daily",
                    ),
                    ContractFieldOption(
                        value="hour",
                        label="Hourly",
                    ),
                    ContractFieldOption(
                        value="custom",
                        label="Other Agreement",
                    ),
                ],
            ),
            ContractField(
                key="salary_allowances",
                label="Salary Allowances",
                type="textarea",
                required=False,
                max_length=2000,
            ),
            ContractField(
                key="salary_review_policy",
                label="Salary Review Policy",
                type="textarea",
                required=True,
                max_length=2000,
            ),
            ContractField(
                key="working_hours",
                label="Working Hours",
                type="textarea",
                required=True,
                max_length=2000,
            ),
            ContractField(
                key="rest_period",
                label="Rest Period",
                type="textarea",
                required=True,
                max_length=2000,
            ),
            ContractField(
                key="protective_equipment",
                label="Work Equipment and Safety",
                type="textarea",
                required=True,
                max_length=2000,
            ),
        ]

    @classmethod
    def _lease_fields(cls) -> list[ContractField]:
        return [
            ContractField(
                key="lessor_name",
                label="Landlord Name",
                type="text",
                required=True,
                max_length=255,
            ),
            ContractField(
                key="lessor_address",
                label="Landlord Address",
                type="textarea",
                required=True,
                max_length=1000,
            ),
            ContractField(
                key="lessor_phone",
                label="Landlord Phone Number",
                type="text",
                required=False,
                max_length=20,
            ),
            ContractField(
                key="lessor_id_number",
                label="Landlord ID Number",
                type="text",
                required=False,
                max_length=32,
            ),
            ContractField(
                key="lessor_representative",
                label="Landlord Representative",
                type="text",
                required=False,
                max_length=255,
            ),
            ContractField(
                key="lessee_name",
                label="Tenant Name",
                type="text",
                required=True,
                max_length=255,
            ),
            ContractField(
                key="lessee_address",
                label="Tenant Address",
                type="textarea",
                required=True,
                max_length=1000,
            ),
            ContractField(
                key="lessee_phone",
                label="Tenant Phone Number",
                type="text",
                required=False,
                max_length=20,
            ),
            ContractField(
                key="lessee_id_number",
                label="Tenant ID Number",
                type="text",
                required=False,
                max_length=32,
            ),
            ContractField(
                key="lessee_representative",
                label="Tenant Representative",
                type="text",
                required=False,
                max_length=255,
            ),
            ContractField(
                key="property_address",
                label="Rental Property Address",
                type="textarea",
                required=True,
                max_length=1500,
            ),
            ContractField(
                key="property_description",
                label="Property Description",
                type="textarea",
                required=True,
                max_length=3000,
            ),
            ContractField(
                key="lease_term_type",
                label="Lease Term",
                type="select",
                required=True,
                options=[
                    ContractFieldOption(
                        value="fixed",
                        label="Fixed Term",
                    ),
                    ContractFieldOption(
                        value="indefinite",
                        label="Indefinite Term",
                    ),
                ],
            ),
            ContractField(
                key="lease_start_date",
                label="Lease Start Date",
                type="date",
                required=True,
            ),
            ContractField(
                key="lease_end_date",
                label="Lease End Date",
                type="date",
                required=False,
            ),
            ContractField(
                key="handover_date",
                label="Handover Date",
                type="date",
                required=True,
            ),
            ContractField(
                key="rent_amount",
                label="Rent Amount (VND)",
                type="number",
                required=True,
                min=1,
            ),
            ContractField(
                key="rent_payment_cycle",
                label="Payment Cycle",
                type="select",
                required=True,
                options=[
                    ContractFieldOption(
                        value="monthly",
                        label="Monthly",
                    ),
                    ContractFieldOption(
                        value="quarterly",
                        label="Quarterly",
                    ),
                    ContractFieldOption(
                        value="six_months",
                        label="Every Six Months",
                    ),
                    ContractFieldOption(
                        value="yearly",
                        label="Yearly",
                    ),
                    ContractFieldOption(
                        value="custom",
                        label="Other Agreement",
                    ),
                ],
            ),
            ContractField(
                key="rent_payment_due",
                label="Payment Due Date / Schedule",
                type="textarea",
                required=True,
                max_length=1000,
            ),
            ContractField(
                key="rent_payment_method",
                label="Rent Payment Method",
                type="select",
                required=True,
                options=[
                    ContractFieldOption(value="cash", label="Cash"),
                    ContractFieldOption(
                        value="bank_transfer",
                        label="Bank Transfer",
                    ),
                    ContractFieldOption(value="other", label="Other"),
                ],
            ),
            ContractField(
                key="deposit_amount",
                label="Security Deposit (VND)",
                type="number",
                required=False,
                min=0,
            ),
            ContractField(
                key="deposit_refund_terms",
                label="Deposit Refund Terms",
                type="textarea",
                required=False,
                max_length=2000,
            ),
            ContractField(
                key="utilities_and_service_fees",
                label="Utilities and Service Fees",
                type="textarea",
                required=True,
                max_length=2000,
            ),
            ContractField(
                key="handover_condition",
                label="Property Handover Condition",
                type="textarea",
                required=False,
                max_length=3000,
            ),
            ContractField(
                key="special_agreements",
                label="Special Agreements",
                type="textarea",
                required=False,
                max_length=3000,
            ),
            ContractField(
                key="signing_date",
                label="Signing Date",
                type="date",
                required=True,
            ),
            ContractField(
                key="effective_date",
                label="Effective Date",
                type="date",
                required=False,
            ),
        ]

    @classmethod
    def get_templates(
        cls,
        contract_type: str | None = None,
    ) -> list[ContractTemplate]:
        templates = [
            ContractTemplate(
                id=cls.LABOR_TEMPLATE_ID,
                name="Employment Contract",
                contract_type="labor",
                description=(
                    "Create an employment contract draft using the "
                    "information provided by both parties. "
                    "Please review and revise the content before signing."
                ),
                fields=cls._labor_fields(),
            ),
            ContractTemplate(
                id=cls.LEASE_TEMPLATE_ID,
                name="Residential Lease Agreement",
                contract_type="lease",
                description=(
                    "Create a residential lease agreement draft using "
                    "the information provided by both parties. "
                    "Please review and revise the content before signing."
                ),
                fields=cls._lease_fields(),
            ),
        ]

        if contract_type is None:
            return templates

        return [
            item
            for item in templates
            if item.contract_type == contract_type
        ]

    @classmethod
    def _get_template(
        cls,
        template_id: str,
    ) -> ContractTemplate | None:
        return next(
            (
                item
                for item in cls.get_templates()
                if item.id == template_id
            ),
            None,
        )

    @staticmethod
    def _parse_date(
        value: Any,
        field_key: str,
    ) -> date:
        if not isinstance(value, str):
            raise ValueError(
                f"Trường {field_key} phải có định dạng YYYY-MM-DD."
            )

        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError(
                f"Trường {field_key} không phải ngày hợp lệ (YYYY-MM-DD)."
            ) from exc

        if parsed.isoformat() != value:
            raise ValueError(
                f"Trường {field_key} phải có định dạng YYYY-MM-DD."
            )

        return parsed

    @staticmethod
    def _add_months(value: date, months: int) -> date:
        month_index = value.month - 1 + months
        year = value.year + month_index // 12
        month = month_index % 12 + 1
        day = min(
            value.day,
            calendar.monthrange(year, month)[1],
        )
        return date(year, month, day)

    @classmethod
    def _validate_common_fields(
        cls,
        template: ContractTemplate,
        data: dict[str, Any],
        conditional_required: set[str] | None = None,
    ) -> None:
        conditional_required = conditional_required or set()

        field_map = {
            field.key: field
            for field in template.fields
        }

        unknown_fields = set(data) - set(field_map)
        if unknown_fields:
            raise ValueError(
                "Dữ liệu chứa field không được hỗ trợ: "
                + ", ".join(sorted(unknown_fields))
            )

        for field in template.fields:
            value = data.get(field.key)
            required = field.required or field.key in conditional_required

            if required and (
                value is None
                or (
                    isinstance(value, str)
                    and not value.strip()
                )
            ):
                raise ValueError(f"Thiếu trường bắt buộc: {field.key}")

            if value is None:
                continue

            if isinstance(value, str) and not value.strip():
                continue

            if field.type in {"text", "textarea"}:
                if not isinstance(value, str):
                    raise ValueError(
                        f"Trường {field.key} phải là chuỗi."
                    )

                if (
                    field.max_length is not None
                    and len(value) > field.max_length
                ):
                    raise ValueError(
                        f"Trường {field.key} không được vượt quá "
                        f"{field.max_length} ký tự."
                    )

            elif field.type == "number":
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(float(value))
                ):
                    raise ValueError(
                        f"Trường {field.key} phải là số hợp lệ."
                    )

                if field.min is not None and value < field.min:
                    raise ValueError(
                        f"Trường {field.key} phải lớn hơn hoặc bằng "
                        f"{field.min}."
                    )

                if field.max is not None and value > field.max:
                    raise ValueError(
                        f"Trường {field.key} phải nhỏ hơn hoặc bằng "
                        f"{field.max}."
                    )

                if (
                    field.key == "probation_days"
                    and not float(value).is_integer()
                ):
                    raise ValueError(
                        "probation_days phải là số nguyên."
                    )

            elif field.type in {"select", "select_or_text"}:
                if not isinstance(value, str):
                    raise ValueError(
                        f"Trường {field.key} phải là chuỗi."
                    )

                allowed_values = {
                    option.value
                    for option in (field.options or [])
                }

                if value not in allowed_values:
                    if (
                        field.type != "select_or_text"
                        or len(value) > (field.max_length or 100)
                    ):
                        raise ValueError(
                            f"Giá trị của {field.key} không hợp lệ."
                        )

            elif field.type == "date":
                cls._parse_date(value, field.key)

    @classmethod
    def _validate_labor_data(
        cls,
        template: ContractTemplate,
        data: dict[str, Any],
    ) -> None:
        term = data.get("contract_term")

        if term == "infinite":
            data["contract_term"] = "indefinite"
            term = "indefinite"

        if term == "indefinite":
            data.pop("end_date", None)

        conditional_required = (
            {"end_date"} if term == "fixed" else set()
        )

        cls._validate_common_fields(
            template,
            data,
            conditional_required,
        )

        if term not in {"fixed", "indefinite"}:
            raise ValueError("contract_term không hợp lệ.")

        start_date = cls._parse_date(
            data.get("start_date"),
            "start_date",
        )

        if term == "fixed":
            end_date = cls._parse_date(
                data.get("end_date"),
                "end_date",
            )

            if end_date <= start_date:
                raise ValueError("end_date phải sau start_date.")

            if end_date > cls._add_months(start_date, 36):
                raise ValueError(
                    "Thời hạn hợp đồng xác định không được vượt quá 36 tháng "
                    "theo quy tắc mặc định của biểu mẫu. Nếu thuộc trường hợp "
                    "ngoại lệ theo pháp luật, cần được rà soát pháp lý riêng."
                )

    @classmethod
    def _validate_lease_data(
        cls,
        template: ContractTemplate,
        data: dict[str, Any],
    ) -> None:
        term = data.get("lease_term_type")

        if term == "indefinite":
            data.pop("lease_end_date", None)

        deposit = data.get("deposit_amount")
        has_deposit = deposit is not None and deposit != ""

        conditional_required = set()

        if term == "fixed":
            conditional_required.add("lease_end_date")

        if has_deposit and float(deposit) > 0:
            conditional_required.add("deposit_refund_terms")
        else:
            data.pop("deposit_refund_terms", None)

        cls._validate_common_fields(
            template,
            data,
            conditional_required,
        )

        if term not in {"fixed", "indefinite"}:
            raise ValueError("lease_term_type không hợp lệ.")

        start_date = cls._parse_date(
            data.get("lease_start_date"),
            "lease_start_date",
        )

        if term == "fixed":
            end_date = cls._parse_date(
                data.get("lease_end_date"),
                "lease_end_date",
            )
            if end_date <= start_date:
                raise ValueError(
                    "lease_end_date phải sau lease_start_date."
                )

        if data.get("effective_date"):
            effective_date = cls._parse_date(
                data["effective_date"],
                "effective_date",
            )
            if effective_date < cls._parse_date(
                data["signing_date"],
                "signing_date",
            ):
                raise ValueError(
                    "effective_date không được trước signing_date."
                )

    @classmethod
    def _validate_data(
        cls,
        template: ContractTemplate,
        data: dict[str, Any],
    ) -> None:
        if template.contract_type == "labor":
            cls._validate_labor_data(template, data)
            return

        if template.contract_type == "lease":
            cls._validate_lease_data(template, data)
            return

        raise ValueError("Loại hợp đồng không được hỗ trợ.")

    @staticmethod
    def _format_salary(value: Any) -> str:
        amount = float(value)

        if amount.is_integer():
            return f"{int(amount):,}".replace(",", ".")

        return (
            f"{amount:,.2f}"
            .replace(",", "X")
            .replace(".", ",")
            .replace("X", ".")
        )

    @staticmethod
    def _format_date(value: str | None) -> str:
        if not value:
            return "Không áp dụng"

        return date.fromisoformat(value).strftime("%d/%m/%Y")

    @classmethod
    def _render_labor_template(
        cls,
        data: dict[str, Any],
    ) -> str:
        template_file = cls.TEMPLATE_DIR / "labor_contract.txt"

        if not template_file.exists():
            raise FileNotFoundError(
                "Không tìm thấy file template labor_contract.txt."
            )

        term_labels = {
            "fixed": "Xác định thời hạn",
            "indefinite": "Không xác định thời hạn",
        }

        gender_labels = {
            "male": "Nam",
            "female": "Nữ",
            "other": "Khác",
        }

        payment_labels = {
            "cash": "Tiền mặt",
            "bank_transfer": "Chuyển khoản",
        }

        # Hỗ trợ cả enum cũ và enum đang được JSON sử dụng.
        period_labels = {
            "month": "hàng tháng",
            "monthly": "hàng tháng",
            "week": "hàng tuần",
            "weekly": "hàng tuần",
            "day": "hằng ngày",
            "daily": "hằng ngày",
            "hour": "theo giờ",
            "hourly": "theo giờ",
            "custom": "theo thỏa thuận",
        }

        probation = data.get("probation_days")
        probation_text = (
            f"{int(probation)} ngày"
            if probation is not None
            else "Không áp dụng thử việc"
        )

        allowances = str(
            data.get("salary_allowances")
            or "Không có khoản phụ cấp bổ sung theo thỏa thuận."
        ).strip()

        period = str(
            data.get("salary_payment_period", "")
        ).strip().lower()

        period_text = period_labels.get(period, period)

        if data.get("contract_term") == "fixed":
            end_date_text = cls._format_date(data.get("end_date"))
        else:
            end_date_text = "Không xác định thời hạn"

        replacements = {
            "{{employer_name}}": str(data["employer_name"]).strip(),
            "{{employer_address}}": str(data["employer_address"]).strip(),
            "{{employer_phone_line}}": (
                f"Số điện thoại: {str(data.get('employer_phone') or '').strip()}"
                if data.get("employer_phone")
                else ""
            ),
            "{{employer_representative}}": str(
                data["employer_representative"]
            ).strip(),
            "{{employer_representative_title}}": str(
                data["employer_representative_title"]
            ).strip(),
            "{{employee_name}}": str(data["employee_name"]).strip(),
            "{{employee_dob}}": cls._format_date(data["employee_dob"]),
            "{{employee_gender}}": gender_labels[data["employee_gender"]],
            "{{employee_address}}": str(data["employee_address"]).strip(),
            "{{employee_phone_line}}": (
                f"Số điện thoại: {str(data.get('employee_phone') or '').strip()}"
                if data.get("employee_phone")
                else ""
            ),
            "{{employee_id_number}}": str(
                data["employee_id_number"]
            ).strip(),
            "{{job_title}}": str(data["job_title"]).strip(),
            "{{job_description}}": str(data["job_description"]).strip(),
            "{{work_location}}": str(data["work_location"]).strip(),
            "{{contract_term}}": term_labels[data["contract_term"]],
            "{{start_date}}": cls._format_date(data["start_date"]),
            "{{end_date}}": end_date_text,
            "{{probation_days}}": probation_text,
            "{{salary}}": cls._format_salary(data["salary"]),
            "{{salary_payment_method}}": payment_labels[
                data["salary_payment_method"]
            ],
            "{{salary_payment_period}}": period_text,
            "{{salary_allowances}}": allowances,
            "{{salary_review_policy}}": str(
                data["salary_review_policy"]
            ).strip(),
            "{{working_hours}}": str(data["working_hours"]).strip(),
            "{{rest_period}}": str(data["rest_period"]).strip(),
            "{{protective_equipment}}": str(
                data["protective_equipment"]
            ).strip(),
        }

        return cls._apply_replacements(template_file, replacements)

    @classmethod
    def _render_lease_template(
        cls,
        data: dict[str, Any],
    ) -> str:
        template_file = cls.TEMPLATE_DIR / "lease_contract.txt"

        if not template_file.exists():
            raise FileNotFoundError(
                "Không tìm thấy file template lease_contract.txt."
            )

        term_text = (
            cls._format_date(data["lease_end_date"])
            if data.get("lease_term_type") == "fixed"
            else "Không xác định thời hạn"
        )

        payment_cycle_labels = {
            "monthly": "Hàng tháng",
            "quarterly": "Hàng quý",
            "six_months": "6 tháng một lần",
            "yearly": "Hàng năm",
            "custom": "Theo thỏa thuận khác",
        }

        payment_method_labels = {
            "cash": "Tiền mặt",
            "bank_transfer": "Chuyển khoản",
            "other": "Khác",
        }

        deposit_amount = data.get("deposit_amount")
        if deposit_amount is not None and float(deposit_amount) > 0:
            deposit_amount_text = cls._format_salary(deposit_amount)
            deposit_terms = str(data["deposit_refund_terms"]).strip()
        else:
            deposit_amount_text = "Không áp dụng"
            deposit_terms = "Không áp dụng"

        effective_date = (
            data.get("effective_date")
            or data["signing_date"]
        )

        replacements = {
            "{{lessor_name}}": str(data["lessor_name"]).strip(),
            "{{lessor_address}}": str(data["lessor_address"]).strip(),
            "{{lessor_phone_line}}": (
                f"Số điện thoại: {str(data.get('lessor_phone') or '').strip()}"
                if data.get("lessor_phone")
                else ""
            ),
            "{{lessor_id_number}}": str(
                data.get("lessor_id_number") or "Không cung cấp"
            ).strip(),
            "{{lessor_representative}}": str(
                data.get("lessor_representative")
                or data["lessor_name"]
            ).strip(),
            "{{lessee_name}}": str(data["lessee_name"]).strip(),
            "{{lessee_address}}": str(data["lessee_address"]).strip(),
            "{{lessee_phone_line}}": (
                f"Số điện thoại: {str(data.get('lessee_phone') or '').strip()}"
                if data.get("lessee_phone")
                else ""
            ),
            "{{lessee_id_number}}": str(
                data.get("lessee_id_number") or "Không cung cấp"
            ).strip(),
            "{{lessee_representative}}": str(
                data.get("lessee_representative")
                or data["lessee_name"]
            ).strip(),
            "{{property_address}}": str(
                data["property_address"]
            ).strip(),
            "{{property_description}}": str(
                data["property_description"]
            ).strip(),
            "{{lease_start_date}}": cls._format_date(
                data["lease_start_date"]
            ),
            "{{lease_end_date}}": term_text,
            "{{handover_date}}": cls._format_date(
                data["handover_date"]
            ),
            "{{rent_amount}}": cls._format_salary(
                data["rent_amount"]
            ),
            "{{rent_payment_cycle}}": payment_cycle_labels[
                data["rent_payment_cycle"]
            ],
            "{{rent_payment_due}}": str(
                data["rent_payment_due"]
            ).strip(),
            "{{rent_payment_method}}": payment_method_labels[
                data["rent_payment_method"]
            ],
            "{{deposit_amount}}": deposit_amount_text,
            "{{deposit_refund_terms}}": deposit_terms,
            "{{utilities_and_service_fees}}": str(
                data["utilities_and_service_fees"]
            ).strip(),
            "{{handover_condition}}": str(
                data.get("handover_condition")
                or "Các bên kiểm tra và xác nhận tình trạng nhà khi bàn giao."
            ).strip(),
            "{{special_agreements}}": str(
                data.get("special_agreements")
                or "Không có thỏa thuận bổ sung."
            ).strip(),
            "{{signing_date}}": cls._format_date(
                data["signing_date"]
            ),
            "{{effective_date}}": cls._format_date(effective_date),
            "{{lessor_id_line}}": (
                f"Số CCCD/CMND: {str(data['lessor_id_number']).strip()}"
                if data.get("lessor_id_number")
                else ""
            ),
            "{{lessor_representative_line}}": (
                f"Người đại diện: {str(data['lessor_representative']).strip()}"
                if data.get("lessor_representative")
                else ""
            ),
            "{{lessee_id_line}}": (
                f"Số CCCD/CMND: {str(data['lessee_id_number']).strip()}"
                if data.get("lessee_id_number")
                else ""
            ),
            "{{lessee_representative_line}}": (
                f"Người đại diện: {str(data['lessee_representative']).strip()}"
                if data.get("lessee_representative")
                else ""
            ),
            "{{lease_term_type}}": (
                "Không xác định thời hạn"
                if data["lease_term_type"] == "indefinite"
                else "Có thời hạn"
            ),
            "{{deposit_clause}}": (
                f"Số tiền đặt cọc: {deposit_amount_text} VNĐ.\n"
                f"Điều kiện hoàn trả: {deposit_terms}"
                if data.get("deposit_amount", 0) > 0
                else "Hai bên không thỏa thuận khoản tiền đặt cọc."
            ),
            "{{lessor_signature_name}}": str(data["lessor_name"]).strip(),
            "{{lessee_signature_name}}": str(data["lessee_name"]).strip(),
        }

        return cls._apply_replacements(template_file, replacements)

    @staticmethod
    def _apply_replacements(
        template_file: Path,
        replacements: dict[str, str],
    ) -> str:
        text = template_file.read_text(encoding="utf-8")

        for placeholder, value in replacements.items():
            text = text.replace(placeholder, value)

        unresolved = re.findall(r"\{\{[^{}]+\}\}", text)

        if unresolved:
            raise ValueError(
                "Template còn placeholder chưa được xử lý: "
                + ", ".join(unresolved)
            )

        return text.strip()

    @classmethod
    def _render_template(
        cls,
        template: ContractTemplate,
        data: dict[str, Any],
    ) -> str:
        if template.id == cls.LABOR_TEMPLATE_ID:
            return cls._render_labor_template(data)

        if template.id == cls.LEASE_TEMPLATE_ID:
            return cls._render_lease_template(data)

        raise ValueError("TEMPLATE_NOT_FOUND")

    def generate(
        self,
        *,
        user_id=None,
        request: GenerateContractRequest,
    ) -> GenerateContractResponse:
        # user_id/db được giữ để tương thích signature hiện có.
        # Không sử dụng chúng để ghi database.

        template = self._get_template(request.template_id)

        if template is None:
            raise ValueError("TEMPLATE_NOT_FOUND")

        if request.contract_type != template.contract_type:
            raise ValueError(
                "Loại hợp đồng không khớp với template."
            )

        data = dict(request.data)

        self._validate_data(template, data)

        rendered_text = self._render_template(template, data)

        return GenerateContractResponse(
            contract_type=template.contract_type,
            text=rendered_text,
        )
