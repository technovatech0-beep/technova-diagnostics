"""TECHNOVA licensing quote client.

The desktop app only requests public price quotes. Payment credentials and
payment verification remain on the licensing server.
"""
import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import urlparse


class LicensingServiceError(RuntimeError):
    pass


def _get_base_url():
    base_url = os.environ.get("TECHNOVA_LICENSING_URL", "").strip().rstrip("/")
    parsed = urlparse(base_url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise LicensingServiceError(
            "TECHNOVA_LICENSING_URL must be a valid HTTPS URL"
        )
    if parsed.username or parsed.password:
        raise LicensingServiceError(
            "Credentials must not be embedded in the licensing URL"
        )
    return base_url


def get_technova_quote(plan, tier, region="MALAWI_ONLY", timeout=8):
    base_url = _get_base_url()
    payload = json.dumps({
        "plan": plan,
        "tier": tier,
        "region": region,
    }).encode("utf-8")
    request = Request(
        f"{base_url}/technova/quotes",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise LicensingServiceError(
            f"Licensing server rejected the quote request (HTTP {exc.code})"
        ) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise LicensingServiceError("Licensing server is unavailable") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LicensingServiceError("Licensing server returned invalid data") from exc

    if not isinstance(result, dict) or result.get("app_name") != "TECHNOVA":
        raise LicensingServiceError("Licensing server returned an invalid quote")
    return result


def create_technova_payment_order(
    customer_name, provider, payment_phone, plan, tier,
    region="MALAWI_ONLY", timeout=8,
):
    """Create a pending server-side order; this does not charge the customer."""
    base_url = _get_base_url()
    payload = json.dumps({
        "customer_name": customer_name,
        "provider": provider,
        "payment_phone": payment_phone,
        "plan": plan,
        "tier": tier,
        "region": region,
    }).encode("utf-8")
    request = Request(
        f"{base_url}/technova/payment-orders",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise LicensingServiceError(
            f"Licensing server rejected the payment order (HTTP {exc.code})"
        ) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise LicensingServiceError("Licensing server is unavailable") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LicensingServiceError("Licensing server returned invalid data") from exc

    if (
        not isinstance(result, dict)
        or result.get("app_name") != "TECHNOVA"
        or result.get("collection_started") is not False
        or result.get("license_activated") is not False
    ):
        raise LicensingServiceError("Licensing server returned an invalid payment order")
    return result


def _post_json(path, payload, timeout=12):
    base_url = _get_base_url()
    request = Request(
        f"{base_url}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise LicensingServiceError(f"Licensing server rejected the request (HTTP {exc.code})") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise LicensingServiceError("Licensing server is unavailable") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LicensingServiceError("Licensing server returned invalid data") from exc
    if not isinstance(result, dict):
        raise LicensingServiceError("Licensing server returned an invalid response")
    return result


def get_local_license_path():
    override = os.environ.get("TECHNOVA_LICENSE_FILE", "").strip()
    return Path(override).expanduser() if override else Path.home() / ".config" / "technova" / "license.key"


def save_local_license_key(license_key, path=None):
    """Store the one-time key with owner-only filesystem permissions."""
    target = Path(path) if path is not None else get_local_license_path()
    if not isinstance(license_key, str) or not license_key.startswith("TECH-"):
        raise LicensingServiceError("Invalid TECHNOVA license key")
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(target.parent, 0o700)
        temporary = target.with_name(target.name + ".tmp")
        temporary.write_text(license_key, encoding="utf-8")
        os.chmod(temporary, 0o600)
        temporary.replace(target)
        os.chmod(target, 0o600)
    except OSError as exc:
        raise LicensingServiceError("Could not securely save the TECHNOVA license key") from exc
    return target


def load_local_license_key(path=None):
    target = path if path is not None else get_local_license_path()
    try:
        key = target.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return key if key.startswith("TECH-") else None


def _validate_order_id(order_id):
    if not isinstance(order_id, str):
        raise LicensingServiceError("Payment order ID is required")
    order_id = order_id.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", order_id):
        raise LicensingServiceError("Payment order ID has an invalid format")
    return order_id


def start_technova_payment_collection(order_id, timeout=12):
    order_id = _validate_order_id(order_id)
    result = _post_json(f"/technova/payment-orders/{order_id}/collect", {}, timeout)
    if result.get("license_activated") is True:
        raise LicensingServiceError("Collection response must not activate a license")
    return result


def verify_technova_payment_order(order_id, timeout=20, license_path=None):
    order_id = _validate_order_id(order_id)
    result = _post_json(f"/technova/payment-orders/{order_id}/verify", {}, timeout)
    key = result.get("license_key")
    if result.get("license_key_returned") is True:
        if not isinstance(key, str) or not key.startswith("TECH-"):
            raise LicensingServiceError("Server reported a license key but did not return a valid key")
        save_local_license_key(key, path=license_path)
    elif key is not None:
        raise LicensingServiceError("Server returned an unexpected license key")
    return {k: v for k, v in result.items() if k != "license_key"}


def validate_technova_license(license_key=None, timeout=12):
    key = license_key or load_local_license_key()
    if not key:
        return {"valid": False, "app_name": "TECHNOVA", "reason": "NO_LOCAL_LICENSE"}
    result = _post_json("/technova/licenses/validate", {"license_key": key}, timeout)
    if result.get("app_name") != "TECHNOVA" or not isinstance(result.get("valid"), bool):
        raise LicensingServiceError("Licensing server returned an invalid license status")
    return result


def validate_saved_technova_license(timeout=12):
    return validate_technova_license(license_key=None, timeout=timeout)
