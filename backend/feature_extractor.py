"""
feature_extractor.py
--------------------
Extracts numerical features from a URL for phishing detection.
Each feature captures a known signal that distinguishes phishing URLs from legitimate ones.
"""

import re
from urllib.parse import urlparse


# Keywords commonly found in phishing URLs
SUSPICIOUS_KEYWORDS = [
    "login", "verify", "bank", "secure", "account", "update", "confirm",
    "signin", "billing", "payment", "password", "credential", "suspended",
    "unlock", "alert", "security", "recover", "validate", "access", "free",
    "winner", "prize", "click", "urgent", "limited", "claim", "reward"
]

# Legitimate TLDs vs shady free TLDs often abused in phishing
SUSPICIOUS_TLDS = [".tk", ".ml", ".ga", ".cf", ".gq", ".xyz", ".top", ".net", ".info"]


def extract_features(url: str) -> list:
    """
    Given a raw URL string, return a list of numeric features.

    Features (in order):
        0  - url_length
        1  - has_at_symbol
        2  - dot_count
        3  - uses_https
        4  - has_hyphen_in_domain
        5  - suspicious_keyword_count
        6  - subdomain_count
        7  - has_ip_address
        8  - path_depth
        9  - has_suspicious_tld
        10 - digit_count_in_domain
        11 - special_char_count
    """
    features = []

    parsed = _safe_parse(url)
    domain = parsed.netloc.lower()
    path = parsed.path.lower()

    # 0. Total URL length — phishing URLs tend to be longer
    features.append(len(url))

    # 1. Presence of "@" — used to trick browsers into ignoring the real domain
    features.append(1 if "@" in url else 0)

    # 2. Number of dots — more dots often mean extra subdomains used to spoof
    features.append(url.count("."))

    # 3. HTTPS usage — phishing sites often skip it (though not always)
    features.append(1 if url.startswith("https://") else 0)

    # 4. Hyphen in domain — legitimate domains rarely use hyphens; phishing does (e.g. paypal-secure.com)
    features.append(1 if "-" in domain else 0)

    # 5. Count of suspicious keywords in the full URL
    url_lower = url.lower()
    keyword_hits = sum(1 for kw in SUSPICIOUS_KEYWORDS if kw in url_lower)
    features.append(keyword_hits)

    # 6. Number of subdomains (dots in netloc minus 1 for the TLD)
    subdomain_count = domain.count(".") - 1 if domain.count(".") > 1 else 0
    features.append(max(0, subdomain_count))

    # 7. IP address used instead of domain name — a classic phishing indicator
    features.append(1 if _has_ip_address(domain) else 0)

    # 8. Depth of URL path — deep paths can indicate obfuscation
    path_parts = [p for p in path.split("/") if p]
    features.append(len(path_parts))

    # 9. Suspicious TLD — free/throwaway TLDs frequently abused by phishers
    has_suspicious_tld = any(domain.endswith(tld) for tld in SUSPICIOUS_TLDS)
    features.append(1 if has_suspicious_tld else 0)

    # 10. Digit count in domain — legitimate domains rarely have many digits
    features.append(sum(c.isdigit() for c in domain))

    # 11. Special character count in full URL (excluding common ones)
    special_chars = re.findall(r'[!$&\'()*+,;=~`]', url)
    features.append(len(special_chars))

    return features


def get_feature_names() -> list:
    """Returns the ordered list of feature names (mirrors extract_features output)."""
    return [
        "url_length",
        "has_at_symbol",
        "dot_count",
        "uses_https",
        "has_hyphen_in_domain",
        "suspicious_keyword_count",
        "subdomain_count",
        "has_ip_address",
        "path_depth",
        "has_suspicious_tld",
        "digit_count_in_domain",
        "special_char_count",
    ]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _safe_parse(url: str):
    """Parse URL safely, adding scheme if missing so urlparse works correctly."""
    if not url.startswith(("http://", "https://")):
        url = "http://" + url
    return urlparse(url)


def _has_ip_address(domain: str) -> bool:
    """Check whether the domain is a raw IPv4 address."""
    # Strip port if present
    host = domain.split(":")[0]
    ipv4_pattern = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")
    return bool(ipv4_pattern.match(host))
