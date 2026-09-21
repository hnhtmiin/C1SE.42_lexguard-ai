"""Check that the configured LLM can be reached and returns text.

Run from the repository root with::

	python data/scripts/test_llm_connection.py

The script reads ``backend/.env`` by default. It performs one real API call,
so the request may incur provider charges.
"""


import argparse
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request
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
	"""Print an error using the code/message convention from the API contract."""
	if details:
		print(f"[{code}] {message} Chi tiết: {details}", file=sys.stderr)
	else:
		print(f"[{code}] {message}", file=sys.stderr)


def load_env_file(path: Path) -> None:
	"""Load simple KEY=VALUE entries without overriding shell variables."""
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
			"max_tokens": 20,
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
		url, headers, body = build_request(settings, prompt)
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
	except (json.JSONDecodeError, KeyError, IndexError, TypeError) as error:
		print_error(ERROR_INTERNAL, "Phản hồi từ LLM không đúng định dạng.", str(error))
		return EXIT_RESPONSE

	if not text:
		print_error(ERROR_INTERNAL, "LLM trả về nội dung rỗng.")
		return EXIT_RESPONSE

	print(
		f"[OK] Kết nối LLM ổn định (HTTP {status_code}, "
		f"provider={settings['provider']})"
	)
	print(f"[OK] Thời gian phản hồi: {response_time_seconds:.3f} giây")
	print(f"[OK] Model phản hồi: {text[:200]}")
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
		default="Trả lời đúng một từ: OK",
		help="Prompt kiểm tra gửi tới LLM",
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
