import logging
import time

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.ingestion.jobs import run_once


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    log = logging.getLogger(__name__)
    log.info("Starting local ingestion worker")
    while True:
        try:
            if not run_once(settings=settings):
                time.sleep(settings.worker_poll_seconds)
        except Exception:
            log.exception("Worker polling error")
            time.sleep(settings.worker_poll_seconds)


if __name__ == "__main__":
    main()
