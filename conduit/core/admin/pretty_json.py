import json
from typing import Any

from django.utils.html import format_html
from django.utils.safestring import SafeString


class PrettyJson:
    @staticmethod
    def of(data: Any) -> SafeString:
        text = json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True)
        return format_html('<pre class="arcade-json">{}</pre>', text)
