"""Every outbound HTTP request gets a timeout: a service that accepts the connection and never answers must not hold a request."""
import requests

HTTP_TIMEOUT = 8      # seconds, applied to connect and to read


def get(url, **kwargs):
    kwargs.setdefault("timeout", HTTP_TIMEOUT)
    return requests.get(url, **kwargs)
