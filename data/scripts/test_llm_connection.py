"""Kiểm tra LLM đã cấu hình có thể kết nối và trả về nội dung.

Chạy từ thư mục gốc của repo bằng lệnh::

	python data/scripts/test_llm_connection.py

Script mặc định đọc ``backend/.env``. Script thực hiện một API call thật,
nên nhà cung cấp có thể tính phí.
"""


import argparse
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path


EXIT_OK = 0
EXIT_CONFIGURATION = 2
EXIT_TIMEOUT = 3
EXIT_NETWORK = 4
EXIT_HTTP = 5
EXIT_RESPONSE = 6

ERROR_VALIDATION = "VALIDATION_ERROR"
ERROR_UNAUTHENTICATED = "UNAUTHENTICATED"
ERROR_FORBIDDEN = "FORBIDDEN"
ERROR_NOT_FOUND = "NOT_FOUND"
ERROR_RATE_LIMITED = "RATE_LIMITED"
ERROR_LLM_UNAVAILABLE = "LLM_SERVICE_UNAVAILABLE"
ERROR_INTERNAL = "INTERNAL_ERROR"


def http_error_code(status_code: int) -> str:
	"""Map common provider HTTP statuses to the API contract codes."""
	if status_code == 400:
		return ERROR_VALIDATION
	if status_code == 401:
		return ERROR_UNAUTHENTICATED
	if status_code == 403:
		return ERROR_FORBIDDEN
	if status_code == 404:
		return ERROR_NOT_FOUND
	if status_code == 429:
		return ERROR_RATE_LIMITED
	if status_code >= 500:
		return ERROR_LLM_UNAVAILABLE
	return ERROR_INTERNAL


def print_error(code: str, message: str, details: str | None = None) -> None:
	"""In lỗi theo quy ước code/message trong API Contract."""
	if details:
		print(f"[{code}] {message} Chi tiết: {details}", file=sys.stderr)
	else:
		print(f"[{code}] {message}", file=sys.stderr)


def load_env_file(path: Path) -> None:
	"""Đọc các dòng KEY=VALUE mà không ghi đè biến môi trường của shell."""
	if not path.is_file():
		return

	for raw_line in path.read_text(encoding="utf-8").splitlines():
		line = raw_line.strip()
		if not line or line.startswith("#") or "=" not in line:
			continue
		key, value = line.split("=", 1)
		key = key.strip()
		value = value.strip().strip('"').strip("'")
		os.environ.setdefault(key, value)


def get_settings(env_file: Path) -> dict[str, str]:
	load_env_file(env_file)
	return {
		"provider": os.getenv("LLM_PROVIDER", "").strip().lower(),
		"api_key": os.getenv("LLM_API_KEY", "").strip(),
		"model": os.getenv("LLM_MODEL", "").strip(),
		"timeout": os.getenv("LLM_TIMEOUT_SECONDS", "60").strip(),
		"base_url": os.getenv("LLM_BASE_URL", "").strip(),
	}


def build_request(settings: dict[str, str], prompt: str) -> tuple[str, dict[str, str], bytes]:
	provider = settings["provider"]
	if provider in {"openai", "openai-compatible", "openai_compatible"}:
		base_url = settings["base_url"] or "https://api.openai.com/v1"
		url = f"{base_url.rstrip('/')}/chat/completions"
		payload = {
			"model": settings["model"],
			"messages": [{"role": "user", "content": prompt}],
			"temperature": 0,
			"max_tokens": 1500,
		}
		headers = {
			"Authorization": f"Bearer {settings['api_key']}",
			"Content-Type": "application/json",
		}
	elif provider == "anthropic":
		url = settings["base_url"] or "https://api.anthropic.com/v1/messages"
		payload = {
			"model": settings["model"],
			"max_tokens": 20,
			"temperature": 0,
			"messages": [{"role": "user", "content": prompt}],
		}
		headers = {
			"x-api-key": settings["api_key"],
			"anthropic-version": "2023-06-01",
			"Content-Type": "application/json",
		}
	else:
		raise ValueError(
			"LLM_PROVIDER phải là anthropic, openai hoặc openai-compatible"
		)

	return url, headers, json.dumps(payload).encode("utf-8")


def extract_text(provider: str, response: dict) -> str:
	if provider in {"openai", "openai-compatible", "openai_compatible"}:
		return response["choices"][0]["message"]["content"].strip()

	content = response["content"]
	return "".join(block["text"] for block in content if block.get("type") == "text").strip()


def build_analysis_prompt(clause: str) -> tuple[str, list[dict[str, str]]]:
	"""Tạo prompt phân tích A.1 bằng text và không đọc file PDF."""
	legal_context = [
		{
			"source_id": "c4d5e6f7-0000-4000-8000-000000000025",
			"article": "Điều 25",
			"content": "Thời gian thử việc không quá 60 ngày đối với công việc có chức danh nghề cần trình độ chuyên môn kỹ thuật từ cao đẳng trở lên.",
			"retrieval_method": "vector",
		},
		{
			"source_id": "b2c3d4e5-0000-4000-8000-000000000024",
			"article": "Điều 24",
			"content": "Người sử dụng lao động và người lao động có thể thỏa thuận về việc làm thử.",
			"retrieval_method": "graph",
			"via_relation": "REFERENCES",
			"expanded_from": "c4d5e6f7-0000-4000-8000-000000000025",
		},
	]
	payload = {"clause": clause, "legal_context": legal_context}
	prompt = f"""Bạn là bộ phận phân tích hợp đồng lao động của LexGuard AI.
Phân tích CLAUSE dựa CHỈ trên LEGAL_CONTEXT được cung cấp.

CLAUSE:
{clause}

LEGAL_CONTEXT:
{json.dumps(legal_context, ensure_ascii=False, indent=2)}

Chỉ trả về JSON thuần, không markdown, không giải thích bên ngoài JSON.
JSON phải đúng schema sau:
{{
  "assessment_status": "ASSESSED" hoặc "INSUFFICIENT_EVIDENCE",
  "risk_level": "HIGH", "MEDIUM", "LOW" hoặc null,
  "is_violation": true, false hoặc null,
  "reason": "giải thích ngắn bằng tiếng Việt",
  "confidence": 0.0 đến 1.0 hoặc null,
  "citations": [{{"source_id": "chỉ chọn source_id trong LEGAL_CONTEXT"}}]
}}

Nếu không đủ căn cứ, bắt buộc dùng INSUFFICIENT_EVIDENCE, đặt risk_level,
is_violation, confidence thành null và citations thành [].
"""
	return prompt, legal_context


def parse_llm_analysis(raw_text: str, legal_context: list[dict[str, str]]) -> dict:
	"""Phân tích và kiểm tra schema LLM trước khi tạo API response."""
	clean_text = raw_text.strip()
	if clean_text.startswith("```"):
		clean_text = clean_text.removeprefix("```").removeprefix("json").removesuffix("```").strip()
	result = json.loads(clean_text)
	if not isinstance(result, dict):
		raise ValueError("LLM output phải là một JSON object.")

	required_fields = {
		"assessment_status",
		"risk_level",
		"is_violation",
		"reason",
		"confidence",
		"citations",
	}
	missing_fields = required_fields - result.keys()
	if missing_fields:
		raise ValueError(f"LLM output thiếu trường: {', '.join(sorted(missing_fields))}.")
	if result["assessment_status"] not in {"ASSESSED", "INSUFFICIENT_EVIDENCE"}:
		raise ValueError("assessment_status không hợp lệ.")
	if result["risk_level"] not in {"HIGH", "MEDIUM", "LOW", None}:
		raise ValueError("risk_level không hợp lệ.")
	if not isinstance(result["citations"], list):
		raise ValueError("citations phải là một danh sách.")

	context_by_id = {item["source_id"]: item for item in legal_context}
	valid_citations = [
		item for item in result["citations"]
		if isinstance(item, dict) and item.get("source_id") in context_by_id
	]
	if result["assessment_status"] == "INSUFFICIENT_EVIDENCE":
		if any(result[field] is not None for field in ("risk_level", "is_violation", "confidence")) or valid_citations:
			raise ValueError("INSUFFICIENT_EVIDENCE phải có các giá trị null và citations rỗng.")
	else:
		result["citations"] = valid_citations
		if not valid_citations:
			result["assessment_status"] = "INSUFFICIENT_EVIDENCE"
			result["risk_level"] = None
			result["is_violation"] = None
			result["confidence"] = None
	return result


def build_api_response(analysis: dict, clause: str, processing_time_ms: int) -> dict:
	"""Đóng gói dữ liệu LLM đã kiểm tra theo response hoàn tất ở mục 4.2."""
	legal_context = {
		"c4d5e6f7-0000-4000-8000-000000000025": {
			"legal_chunk_id": "c4d5e6f7-0000-4000-8000-000000000025",
			"law": "Bộ luật Lao động 2019",
			"article": "Điều 25",
			"article_title": "Thời gian thử việc",
			"quote": "Thời gian thử việc không quá 60 ngày...",
		},
		"b2c3d4e5-0000-4000-8000-000000000024": {
			"legal_chunk_id": "b2c3d4e5-0000-4000-8000-000000000024",
			"law": "Bộ luật Lao động 2019",
			"article": "Điều 24",
			"article_title": "Thử việc",
			"quote": "Người sử dụng lao động và người lao động có thể thỏa thuận...",
		},
	}
	citations = [legal_context[item["source_id"]] for item in analysis["citations"]]
	return {
		"session_id": str(uuid.uuid4()),
		"contract_type": "labor",
		"status": "completed",
		"summary": {
			"total_clauses": 1,
			"high": int(analysis["risk_level"] == "HIGH"),
			"medium": int(analysis["risk_level"] == "MEDIUM"),
			"low": int(analysis["risk_level"] == "LOW"),
			"insufficient": int(analysis["assessment_status"] == "INSUFFICIENT_EVIDENCE"),
		},
		"processing_time_ms": processing_time_ms,
		"clauses": [
			{
				"clause_id": str(uuid.uuid4()),
				"clause_no": 1,
				"content": clause,
				"assessment_status": analysis["assessment_status"],
				"risk_level": analysis["risk_level"],
				"is_violation": analysis["is_violation"],
				"reason": analysis["reason"],
				"confidence": analysis["confidence"],
				"citations": citations,
			}
		],
	}


def run_check(settings: dict[str, str], prompt: str) -> int:
	try:
		timeout = float(settings["timeout"])
	except ValueError:
		print_error(ERROR_VALIDATION, "LLM_TIMEOUT_SECONDS phải là số.")
		return EXIT_CONFIGURATION
	if timeout <= 0:
		print_error(ERROR_VALIDATION, "LLM_TIMEOUT_SECONDS phải lớn hơn 0.")
		return EXIT_CONFIGURATION

	missing = [name for name in ("provider", "api_key", "model") if not settings[name]]
	if missing:
		print_error(
			ERROR_VALIDATION,
			f"Thiếu cấu hình: {', '.join(missing)}.",
		)
		return EXIT_CONFIGURATION

	try:
		analysis_prompt, legal_context = build_analysis_prompt(prompt)
		url, headers, body = build_request(settings, analysis_prompt)
	except ValueError as error:
		print_error(ERROR_VALIDATION, str(error))
		return EXIT_CONFIGURATION

	request = urllib.request.Request(url, data=body, headers=headers, method="POST")
	started_at = time.perf_counter()
	try:
		with urllib.request.urlopen(request, timeout=timeout) as result:
			raw_response = result.read().decode("utf-8")
			status_code = result.status
		response_time_seconds = time.perf_counter() - started_at
	except urllib.error.HTTPError as error:
		response_time_seconds = time.perf_counter() - started_at
		detail = error.read().decode("utf-8", errors="replace")[:500]
		code = http_error_code(error.code)
		messages = {
			400: "Yêu cầu gửi tới LLM không hợp lệ.",
			401: "API key LLM không hợp lệ hoặc đã hết hạn.",
			403: "Không có quyền gọi dịch vụ LLM.",
			404: "Không tìm thấy endpoint hoặc model LLM.",
			429: "Nhà cung cấp LLM đang giới hạn số lần gọi.",
		}
		message = messages.get(error.code, "Dịch vụ LLM không phản hồi thành công.")
		print_error(
			code,
			f"HTTP {error.code}: {message} Sau {response_time_seconds:.3f} giây.",
			detail,
		)
		return EXIT_HTTP
	except (urllib.error.URLError, socket.timeout, TimeoutError) as error:
		response_time_seconds = time.perf_counter() - started_at
		reason = getattr(error, "reason", error)
		if isinstance(reason, socket.timeout) or "timed out" in str(reason).lower():
			print_error(
				ERROR_INTERNAL,
				f"HTTP 500: Không kết nối được dịch vụ LLM trong thời gian "
				f"chờ {timeout:g}s ({response_time_seconds:.3f} giây).",
			)
			return EXIT_HTTP
		print_error(
			ERROR_INTERNAL,
			f"HTTP 500: Không kết nối được dịch vụ LLM sau "
			f"{response_time_seconds:.3f} giây.",
			str(reason),
		)
		return EXIT_HTTP

	try:
		response = json.loads(raw_response)
		text = extract_text(settings["provider"], response)
		analysis = parse_llm_analysis(text, legal_context)
	except (json.JSONDecodeError, KeyError, IndexError, TypeError) as error:
		print_error(ERROR_INTERNAL, "Phản hồi từ LLM không đúng định dạng.", str(error))
		return EXIT_RESPONSE
	except ValueError as error:
		print_error(ERROR_INTERNAL, "LLM không trả đúng schema phân tích.", str(error))
		return EXIT_RESPONSE

	if not analysis["reason"]:
		print_error(ERROR_INTERNAL, "LLM trả về reason rỗng.")
		return EXIT_RESPONSE

	api_response = build_api_response(
		analysis,
		prompt,
		processing_time_ms=round(response_time_seconds * 1000),
	)
	print(json.dumps(api_response, ensure_ascii=False, indent=2))
	return EXIT_OK


def main() -> int:
	parser = argparse.ArgumentParser(description="Test kết nối tới LLM đã cấu hình.")
	parser.add_argument(
		"--env-file",
		type=Path,
		default=Path(__file__).resolve().parents[2] / ".env",
		help="Đường dẫn file .env (mặc định: .env)",
	)
	parser.add_argument(
		"--prompt",
		default="Thời gian thử việc của người lao động là 90 ngày.",
		help="Nội dung điều khoản hợp đồng mẫu gửi cho LLM; không phải đường dẫn PDF",
	)
	parser.add_argument(
		"--base-url",
		default=None,
		help=(
			"Base URL của LLM. Ưu tiên cao hơn LLM_BASE_URL, "
		),
	)
	args = parser.parse_args()
	settings = get_settings(args.env_file)
	if args.base_url is not None:
		settings["base_url"] = args.base_url.strip()
	return run_check(settings, args.prompt)


if __name__ == "__main__":
	sys.exit(main())
