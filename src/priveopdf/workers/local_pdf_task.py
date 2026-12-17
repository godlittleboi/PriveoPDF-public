"""Single bounded request. No PDF parser runs in the user interface."""

from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path

from priveopdf.workers.local_confinement import confine
from priveopdf.workers.network_isolation import document_namespace_verified


def _execute(request: dict) -> dict:
    source = Path(request["source"])
    keys = [Path(f) for f in request["keys"]]
    private = Path.cwd()
    confine((source, *keys), private)
    target = private / "output.pdf"
    op = request["op"]
    if op in ("objects", "object_move", "object_resize", "object_remove", "object_replace"):
        from priveopdf.engine.pdf_objects import edit_objects

        if len(keys) != int(op == "object_replace"):
            raise ValueError("layout")
        return edit_objects(
            source,
            target,
            op,
            request["first"],
            request["occurrence"],
            request["dx"],
            request["dy"],
            keys[0] if keys else None,
            scale_x=request["scale_x"],
            scale_y=request["scale_y"],
            nested=request["nested"],
        )
    if op == "proofs":
        from priveopdf.engine.signature_proofs import inspect_proofs

        return inspect_proofs(source, keys, request["roles"])
    if op == "attachment":
        from priveopdf.engine.private_copy import extract_attachment

        return extract_attachment(source, private / "output.bin", request["first"])
    if op in {"privacy", "audit"}:
        from priveopdf.engine.private_copy import privacy

        return privacy(
            source, target, request["metadata"], request["remove"], keys[0] if keys else None
        )
    if op in {"encrypt", "decrypt", "certificates"}:
        from priveopdf.engine.recipient import certificate, recipient_copy

        if op == "certificates":
            return {"certs": [certificate(k)[1] for k in keys]}
        recipient_copy(source, target, keys, request["password"], op == "decrypt")
        return {"done": True}
    raise ValueError("action")


def main() -> int:
    if not document_namespace_verified():
        return 78
    import resource

    logging.disable(logging.CRITICAL)
    os.umask(0o077)
    for which, limit in [
        (resource.RLIMIT_CORE, 0),
        (resource.RLIMIT_FSIZE, 256 * 1024**2),
        (resource.RLIMIT_AS, 2500 * 1024**2),
        (resource.RLIMIT_CPU, 75),
    ]:
        resource.setrlimit(which, (limit, limit))
    try:
        data = _execute(json.loads(sys.stdin.buffer.read(131072)))
        response = json.dumps(data, ensure_ascii=False).encode()
        if len(response) > 256 * 1024:
            return 2
        sys.stdout.buffer.write(response)
        return 0
    except Exception as exc:
        # Never serialize a parsing exception, path, passphrase, or text sample.
        code = exc.args[0] if type(exc) is ValueError and exc.args else ""
        if isinstance(code, str) and code in (
            "proof",
            "stale_proof",
            "conflict_proof",
            "integrity",
            "long",
            "empty",
            "pages",
            "linked",
            "limit",
            "credential",
            "signed",
            "layout",
            "outside",
            "image",
        ):
            sys.stdout.write(json.dumps({"error": code}))
            return 0
        return 2


if __name__ == "__main__":
    sys.exit(main())
