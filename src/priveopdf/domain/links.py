"""One policy for PDF web links, and for the names shown verbatim beside them."""

import re
import unicodedata


def plain_line(text: str) -> bool:
    """One line in any script: `isprintable` also refuses no-break spaces and joiners.

    Reversing characters stay refused, the name is shown and compared by the user.
    """
    return not re.search("[\u202a-\u202e\u2066-\u2069]", text) and not any(
        unicodedata.category(char) in {"Cc", "Cs", "Zl", "Zp"} for char in text
    )


def valid_https(value: object) -> bool:
    """An unambiguous URL that can be displayed verbatim in a plain-text prompt."""
    if not isinstance(value, str) or not value.startswith("https://") or len(value) > 512:
        return False
    if not re.fullmatch(r"[A-Za-z0-9._~:/?#\[\]!$&'()*+,;=%-]+", value):
        return False
    if re.search(r"%(?![A-Fa-f0-9]{2})|%(?:0.|1.|7[fF]|5[cC])", value):
        return False
    host = re.split(r"[/#?]", value[8:], maxsplit=1)[0]
    parts = host.lower().split(".")
    return (
        len(host) <= 253
        and len(parts) >= 2
        and parts[-1].isalpha()
        and len(parts[-1]) >= 2
        and parts[-1] not in {"local", "localhost", "internal", "lan", "home", "onion"}
        and all(
            not label.startswith("xn--")
            and re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
            for label in parts
        )
    )
