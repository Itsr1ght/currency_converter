import logging
import os

import uvicorn

VERSION = "0.0.2"

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

prodution = os.getenv("PROD") or False


def run():
    uvicorn.run(
        "currency_converter.app:app",
        reload=(not prodution),
        log_level="info" if prodution else "debug",
    )


if __name__ == "__main__":
    run()
