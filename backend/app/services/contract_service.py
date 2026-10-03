"""Service cho Contract Generation.

Template được render tất định bằng cách thay placeholder.
Không sử dụng LLM ở bước Create Contract.
"""

from pathlib import Path
from typing import Any

from app.models.analysis import ContractType
from app.repositories.contract_repository import ContractRepository
from app.schemas.contract import (
    ContractField,
    ContractFieldOption,
    ContractTemplate,
    GenerateContractRequest,
    GenerateContractResponse,
)


class ContractService:
    """Business logic cho tạo hợp đồng."""

    TEMPLATE_DIR = Path(__file__).resolve().parents[2] / "templates"

    def __init__(self, db):
        self.repository = ContractRepository(db)

    @classmethod
    def get_templates(
        cls,
        contract_type: str | None = None,
    ) -> list[ContractTemplate]:
        """Trả danh sách template hiện có."""

        templates = [
            ContractTemplate(
                id="tpl_labor_basic",
                name="Hợp đồng lao động (cơ bản)",
                contract_type="labor",
                description=(
                    "Mẫu hợp đồng lao động cơ bản, "
                    "dùng để tạo bản nháp trước khi rà soát."
                ),
                fields=[
                    ContractField(
                        key="employer_name",
                        label="Tên người sử dụng lao động",
                        type="text",
                        required=True,
                        max_length=255,
                    ),
                    ContractField(
                        key="employee_name",
                        label="Tên người lao động",
                        type="text",
                        required=True,
                        max_length=255,
                    ),
                    ContractField(
                        key="salary",
                        label="Mức lương (VNĐ/tháng)",
                        type="number",
                        required=True,
                        min=0,
                    ),
                    ContractField(
                        key="probation_days",
                        label="Số ngày thử việc",
                        type="number",
                        required=False,
                        min=0,
                    ),
                    ContractField(
                        key="start_date",
                        label="Ngày bắt đầu",
                        type="date",
                        required=False,
                    ),
                    ContractField(
                        key="contract_term",
                        label="Loại thời hạn",
                        type="select",
                        required=False,
                        options=[
                            ContractFieldOption(
                                value="fixed",
                                label="Xác định thời hạn",
                            ),
                            ContractFieldOption(
                                value="indefinite",
                                label="Không xác định thời hạn",
                            ),
                        ],
                    ),
                ],
            ),
        ]

        if contract_type is None:
            return templates

        return [
            template
            for template in templates
            if template.contract_type == contract_type
        ]

    @classmethod
    def _get_template(
        cls,
        template_id: str,
    ) -> ContractTemplate | None:
        """Tìm template theo ID."""

        for template in cls.get_templates():
            if template.id == template_id:
                return template

        return None

    @classmethod
    def _validate_data(
        cls,
        template: ContractTemplate,
        data: dict[str, Any],
    ) -> None:
        """Kiểm tra dữ liệu theo metadata của template."""

        for field in template.fields:
            value = data.get(field.key)

            if field.required and (
                value is None
                or (isinstance(value, str) and not value.strip())
            ):
                raise ValueError(
                    f"Thiếu trường bắt buộc: {field.key}"
                )

            if value is None:
                continue

            if field.type == "text":
                if not isinstance(value, str):
                    raise ValueError(
                        f"Trường {field.key} phải là chuỗi."
                    )

                if (
                    field.max_length is not None
                    and len(value) > field.max_length
                ):
                    raise ValueError(
                        f"Trường {field.key} vượt quá "
                        f"{field.max_length} ký tự."
                    )

            elif field.type == "number":
                if isinstance(value, bool) or not isinstance(
                    value,
                    (int, float),
                ):
                    raise ValueError(
                        f"Trường {field.key} phải là số."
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

            elif field.type == "select":
                if not isinstance(value, str):
                    raise ValueError(
                        f"Trường {field.key} phải là chuỗi."
                    )

                allowed_values = {
                    option.value
                    for option in (field.options or [])
                }

                if value not in allowed_values:
                    raise ValueError(
                        f"Giá trị của {field.key} không hợp lệ."
                    )

            elif field.type == "date":
                if not isinstance(value, str):
                    raise ValueError(
                        f"Trường {field.key} phải có dạng YYYY-MM-DD."
                    )

                parts = value.split("-")

                if (
                    len(parts) != 3
                    or len(parts[0]) != 4
                    or len(parts[1]) != 2
                    or len(parts[2]) != 2
                ):
                    raise ValueError(
                        f"Trường {field.key} phải có dạng YYYY-MM-DD."
                    )

    @staticmethod
    def _format_salary(value: Any) -> str:
        """Format tiền lương theo định dạng dễ đọc."""

        if isinstance(value, float) and value.is_integer():
            value = int(value)

        if isinstance(value, int):
            return f"{value:,}".replace(",", ".")

        return str(value)

    @classmethod
    def _render_template(
        cls,
        template: ContractTemplate,
        data: dict[str, Any],
    ) -> str:
        """Render template thành text hợp đồng."""

        template_file = cls.TEMPLATE_DIR / "labor_contract.txt"

        if template.id == "tpl_labor_basic":
            if not template_file.exists():
                raise FileNotFoundError(
                    "Không tìm thấy file template labor_contract.txt."
                )

            text = template_file.read_text(
                encoding="utf-8",
            )

            replacements = {
                "{{employer_name}}": str(
                    data.get("employer_name", "")
                ),
                "{{employee_name}}": str(
                    data.get("employee_name", "")
                ),
                "{{salary}}": cls._format_salary(
                    data.get("salary", "")
                ),
                "{{probation_days}}": str(
                    data.get("probation_days", "")
                ),
                "{{start_date}}": str(
                    data.get("start_date", "")
                ),
                "{{contract_term}}": str(
                    data.get("contract_term", "")
                ),
            }

            for placeholder, value in replacements.items():
                text = text.replace(
                    placeholder,
                    value,
                )

            return text.strip()

        raise ValueError("TEMPLATE_NOT_FOUND")

    def generate(
        self,
        *,
        user_id,
        request: GenerateContractRequest,
    ) -> GenerateContractResponse:
        """Validate, render và tạo analysis session."""

        template = self._get_template(request.template_id)

        if template is None:
            raise ValueError("TEMPLATE_NOT_FOUND")

        if request.contract_type != template.contract_type:
            raise ValueError(
                "Loại hợp đồng không khớp với template."
            )

        self._validate_data(
            template,
            request.data,
        )

        contract_type = ContractType(
            template.contract_type
        )

        text = self._render_template(
            template,
            request.data,
        )

        session = self.repository.create_generated_session(
            user_id=user_id,
            contract_type=contract_type,
            working_text=text,
        )

        return GenerateContractResponse(
            session_id=str(session.id),
            contract_type=session.contract_type.value,
            source_type=session.source_type.value,
            status=session.status.value,
            text=session.working_text or "",
            expires_at=session.expires_at,
        )