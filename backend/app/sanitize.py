"""Server-side HTML sanitization for document content.

The allowlist matches what the editor can produce. Anything else is removed:
disallowed tags are unwrapped (their text is kept), <script>/<style> are dropped
together with their contents, and every attribute (including on* handlers,
style, href) is stripped.
"""

import nh3

ALLOWED_TAGS = {"p", "br", "strong", "em", "u", "h1", "h2", "h3", "ul", "ol", "li", "blockquote"}


def sanitize_html(html: str) -> str:
    return nh3.clean(html, tags=ALLOWED_TAGS, attributes={})
