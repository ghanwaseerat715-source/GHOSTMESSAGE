import logging

logger = logging.getLogger("ghostmessage.audit")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


def record_security_event(event: str, media_type: str, success: bool) -> None:
    # Never log passwords, plaintext messages, uploaded bytes, or user-provided filenames.
    logger.info("event=%s media=%s success=%s", event, media_type, success)
