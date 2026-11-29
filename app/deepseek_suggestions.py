import json
import math
import os

import requests
from werkzeug.exceptions import BadGateway, ServiceUnavailable


_API_URL = 'https://api.deepseek.com/chat/completions'
_FIELD_LIMITS = {
    'title': 120,
    'description': 800,
    'completion_criteria': 500,
}

_SYSTEM_PROMPT = """
Draft practical business operations tasks for a restaurant operations manager
reviewing a retrospective inspection analysis. Write in English.

Return only a JSON object with this exact shape:
{"suggestions":[{"title":"...", "description":"...", "completion_criteria":"..."}]}
Return one to three suggestions. Each suggestion must contain exactly those
three non-empty string fields. The maximum lengths are 120 characters for
title, 800 for description, and 500 for completion_criteria.
Aim well below these limits: use a title under 80 characters, a description
under 450 characters and completion_criteria under 250 characters. Write one
or two short sentences per field. Do not restate every metric or repeat the
full background; include only the operational action and essential scope.

Lead with one actionable task: arrange a small on-site inspection pilot for
active stores. Ask an operations supervisor to select and approve the stores
using current records and existing inspection priorities, then arrange visits
using the standard inspection checklist. Do not use the historical ranking as
a dispatch list. Do not treat the historical review budget as a live visit
quota or prescribe a specific number of stores.

Use the supplied aggregate metrics only to explain why the proposed scope and
selection method are appropriate. Failure capture applies to the reported
review budget; ROC AUC is not specific to that budget. Do not claim that an
observed capture advantage is reliable or that historical results establish
current food safety conditions or predict future outcomes.

Add another task only if it is operationally distinct and useful. For example,
a follow-up visit may be proposed as a conditional task, triggered only when a
current finding or an open follow-up requirement has been verified. Do not
imply that any such finding or requirement already exists. Return one strong
suggestion rather than padding the output with duplicate tasks, report-writing
assignments, or requests to restate the metrics.

Start each title with an action verb. In the description, specify what to do
and how the human reviewer should choose or approve the scope. Write
completion_criteria so a reviewer can verify execution, such as an approved
store list with selection reasons, completed visit checklists, or a recorded
follow-up outcome. Do not treat a plan or a written summary alone as proof
that a site visit took place.

Do not invent stores, addresses, violations, findings, staff names, deadlines,
or remediation needs. You may name a responsible role, but leave the actual
assignee and due date to the human reviewer. Do not prescribe corrective
changes for any specific store or recommend rolling out the historical ranking.
""".strip()


def _report_summary(report):
    metrics = report['result'].get('metrics')
    if not isinstance(metrics, dict):
        raise BadGateway('The analysis report is missing summary metrics.')

    ranges = {
        'budget_percent': (5, 50),
        'model_fail_capture': (0, 1),
        'risk_baseline_fail_capture': (0, 1),
        'roc_auc': (0, 1),
    }
    summary = {}
    for field, (lower, upper) in ranges.items():
        value = metrics.get(field)
        if (
            type(value) not in (int, float)
            or not lower <= value <= upper
            or not math.isfinite(value)
        ):
            raise BadGateway('The analysis report contains invalid summary metrics.')
        summary[field] = value

    return summary


def _parse_suggestions(response):
    try:
        choice = response.json()['choices'][0]
        if choice['finish_reason'] != 'stop':
            raise ValueError('The model did not complete its response.')

        content = choice['message']['content']
        if not isinstance(content, str) or len(content) > 12000:
            raise ValueError('Invalid model response content.')

        data = json.loads(content)
        if not isinstance(data, dict) or set(data) != {'suggestions'}:
            raise ValueError('Invalid suggestion response object.')

        suggestions = data['suggestions']
        if not isinstance(suggestions, list) or not 1 <= len(suggestions) <= 3:
            raise ValueError('Invalid suggestion count.')

        cleaned = []
        for suggestion in suggestions:
            if not isinstance(suggestion, dict) or set(suggestion) != set(_FIELD_LIMITS):
                raise ValueError('Invalid suggestion fields.')

            item = {}
            for field, limit in _FIELD_LIMITS.items():
                value = suggestion[field]
                if not isinstance(value, str) or not 1 <= len(value.strip()) <= limit:
                    raise ValueError('Invalid suggestion text.')
                item[field] = value.strip()
            cleaned.append(item)

        return cleaned
    except (ValueError, TypeError, KeyError, IndexError) as exc:
        raise BadGateway(
            'DeepSeek returned an invalid suggestion response.'
        ) from exc


def generate_suggestions(report):
    api_key = os.getenv('DEEPSEEK_API_KEY', '').strip()
    model = os.getenv('DEEPSEEK_MODEL', 'deepseek-flash').strip()
    if not api_key or not model:
        raise ServiceUnavailable('DeepSeek suggestions are not configured.')

    from urllib.parse import urlsplit
    base_url = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com').strip().rstrip('/')
    parsed = urlsplit(base_url)
    if parsed.scheme != 'https' or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ServiceUnavailable('The AI provider endpoint is not configured correctly.')
    summary = _report_summary(report)
    payload = {
        'model': model,
        'messages': [
            {'role': 'system', 'content': _SYSTEM_PROMPT},
            {'role': 'user', 'content': json.dumps({
                'context': (
                    'Retrospective evaluation on held-out 2025 inspection events, '
                    'not a list of active stores. Failure capture and ROC AUC '
                    'are fractions from 0 to 1. The review budget is a percentage '
                    'of historical inspection events. The risk baseline and model '
                    'are compared at the same review budget. No current store '
                    'roster or verified site-level findings are provided.'
                ),
                'metrics': summary,
            })},
        ],
        'response_format': {'type': 'json_object'},
        'thinking': {'type': 'disabled'},
        'max_tokens': 1200,
        'stream': False,
    }

    try:
        response = requests.post(
            base_url + '/chat/completions',
            headers={'Authorization': f'Bearer {api_key}'},
            json=payload,
            timeout=(5, 20),
            allow_redirects=False,
        )
    except requests.Timeout as exc:
        raise BadGateway('DeepSeek timed out while generating suggestions.') from exc
    except requests.RequestException as exc:
        raise BadGateway('Could not connect to DeepSeek.') from exc

    if response.status_code in (401, 403):
        raise BadGateway('DeepSeek rejected the configured credentials.')
    if response.status_code == 429:
        raise ServiceUnavailable(
            'DeepSeek is rate limited. Try generating suggestions again later.'
        )
    if response.status_code != 200:
        raise BadGateway(
            f'DeepSeek could not generate suggestions (HTTP {response.status_code}).'
        )

    return _parse_suggestions(response)
