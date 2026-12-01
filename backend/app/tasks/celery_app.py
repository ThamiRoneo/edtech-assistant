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
celery_app.conf.broker_use_ssl = {"ssl_cert_reqs": ssl.CERT_NONE}
celery_app.conf.redis_backend_use_ssl = {"ssl_cert_reqs": ssl.CERT_NONE}
