import ssl
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from celery import Celery

from app.core.config import settings


broker_url = settings.REDIS_URL
if broker_url.startswith("rediss://") and "ssl_cert_reqs" not in broker_url:
    parts = urlsplit(broker_url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query["ssl_cert_reqs"] = "CERT_NONE"
    broker_url = urlunsplit(parts._replace(query=urlencode(query)))

celery_app = Celery(
    "edtech",
    broker=broker_url,
    backend=broker_url,
    include=["app.tasks.grading"],
)
# Only apply SSL options for rediss:// URLs; passing them with a plain
# redis:// scheme makes Celery's Redis backend raise
# E_REDIS_SSL_PARAMS_AND_SCHEME_MISMATCH, so local plain-Redis stacks
# (docker-compose) could never start the worker.
if broker_url.startswith("rediss://"):
    celery_app.conf.broker_use_ssl = {"ssl_cert_reqs": ssl.CERT_NONE}
    celery_app.conf.redis_backend_use_ssl = {"ssl_cert_reqs": ssl.CERT_NONE}
