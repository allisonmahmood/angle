"""Static link preview for messaging apps."""

import os

import reflex as rx
from reflex.config import get_config

# Link previews need absolute URLs. On Railway, Reflex defaults to localhost.
domain = os.getenv("RAILWAY_PUBLIC_DOMAIN")
origin = f"https://{domain}" if domain else get_config().frontend_url.rstrip("/")

head = [
    rx.el.link(rel="icon", href="/favicon.ico"),
    rx.el.meta(name="description", content="Analyze the news"),
    rx.el.meta(property="og:type", content="website"),
    rx.el.meta(property="og:title", content="Angle"),
    rx.el.meta(property="og:description", content="Analyze the news"),
    rx.el.meta(property="og:url", content=f"{origin}/"),
    rx.el.meta(property="og:image", content=f"{origin}/preview.png"),
    rx.el.meta(property="og:image:width", content="1200"),
    rx.el.meta(property="og:image:height", content="630"),
    rx.el.meta(property="og:image:alt", content="Angle. Analyze the news"),
    rx.el.meta(name="twitter:card", content="summary_large_image"),
]
