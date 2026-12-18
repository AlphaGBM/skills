"""AlphaGBM workflow runner. Generated into each installable workflow package."""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import sys
import stat
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, urlencode, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

HOSTS = {"www.alphagbm.com", "alphagbm.com", "dev.alphagbm.com", "aws-api.alphagbm.com", "aws-staging-api.alphagbm.com"}
MAX_BYTES = 12_000_000
MAX_ERROR_BYTES = 16_384
TICKER = re.compile(r"^[A-Z0-9][A-Z0-9.^=-]{0,23}$")
REVISION = re.compile(r"^sha256:[0-9a-f]{64}$")


class WorkflowError(Exception):
    def __init__(self, code, message, details=None):
        self.code, self.message, self.details = code, message, details or {}
        super().__init__(message)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


def declared_workflow(value, slug, language, revision=None):
    if not isinstance(value, dict) or not isinstance(slug, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug) or len(slug) > 255:
        return None
    identifier = value.get('id')
    choices = {
        'news-impact': ('news', {'news'}),
        'report-breakdown': ('report', {'owned_research', 'institutional_summary', 'owned_research_summary'}),
    }
    if not isinstance(identifier, str) or identifier not in choices:
        return None
    command, kinds = choices[identifier]
    parameters = value.get('parameters')
    if (language not in ('en', 'zh') or not isinstance(parameters, dict)
            or type(parameters.get('revision')) is not int or not 1 <= parameters['revision'] <= 2147483647
            or parameters.get('lang') != language or not isinstance(value.get('kind'), str) or value['kind'] not in kinds
            or (revision is not None and parameters['revision'] != revision)
            or value.get('command') != command or value.get('contractVersion') != identifier + '.v1'
            or value.get('endpoint') != f'/api/insights/catalogue/{slug}/{identifier}'
            or value.get('access') != 'public_read'):
        return None
    return {'id': identifier, 'kind': value['kind'], 'command': command,
            'contractVersion': identifier + '.v1', 'endpoint': value['endpoint'],
            'parameters': {'lang': language, 'revision': parameters['revision']}, 'access': 'public_read'}


def editorial_http_error(error, path):
    parsed = urlparse(path)
    match = re.fullmatch(r'/api/insights/catalogue/([a-z0-9]+(?:-[a-z0-9]+)*)/(news-impact|report-breakdown)', parsed.path)
    if not match or error.code not in (400, 404, 409, 422):
        return None
    try:
        raw = error.read(MAX_ERROR_BYTES + 1)
        if len(raw) > MAX_ERROR_BYTES:
            return None
        payload = json.loads(raw, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
    except (ValueError, UnicodeError, OSError, TypeError):
        return None
    if not isinstance(payload, dict):
        return None
    prefix = 'news' if match[2] == 'news-impact' else 'report'
    mappings = {
        'article_workflow_mismatch': (422, 'WORKFLOW_MISMATCH', 'This public article needs a different workflow. Check the declared command; no automatic follow-up call was made.'),
        prefix + '_revision_changed': (409, 'REVISION_CHANGED', 'The published revision changed. Read the current catalogue and confirm the new revision before continuing.'),
        prefix + '_evidence_unavailable': (422, 'EVIDENCE_UNAVAILABLE', 'Published evidence in the requested language is unavailable. Do not invent a result or silently change languages.'),
        'invalid_' + prefix + '_workflow_request': (400, 'INVALID_WORKFLOW_REQUEST', 'Check the published slug, language and positive revision number.'),
        prefix + '_not_found': (404, 'NOT_FOUND', 'This article is not available in the public catalogue. No archive or paid lookup was attempted.'),
    }
    server_code = payload.get('code')
    if not isinstance(server_code, str) or server_code not in mappings:
        return None
    status, code, message = mappings[server_code]
    if status != error.code:
        return None
    details = {'httpStatus': status, 'serverCode': server_code}
    if code == 'REVISION_CHANGED' and type(payload.get('currentRevision')) is int and 1 <= payload['currentRevision'] <= 2147483647:
        details['currentRevision'] = payload['currentRevision']
    if code == 'WORKFLOW_MISMATCH':
        language = parse_qs(parsed.query).get('lang', ['en'])[0]
        declared = declared_workflow(payload.get('workflow'), match[1], language)
        if declared and declared['id'] != match[2] and payload.get('requestedWorkflow') == match[2]:
            details['workflow'] = declared
    return WorkflowError(code, message, details)


def base_url():
    value = os.environ.get("ALPHAGBM_BASE_URL", "https://www.alphagbm.com").rstrip("/")
    parsed = urlparse(value)
    if parsed.hostname == "alphagbm.com":
        # The bare domain answers 307 to www and the opener below refuses
        # redirects, so normalise it before the origin check.
        value = value.replace("://alphagbm.com", "://www.alphagbm.com", 1)
        parsed = urlparse(value)
    try:
        valid_port = parsed.port in (None, 443)
    except ValueError:
        valid_port = False
    if parsed.scheme != "https" or parsed.hostname not in HOSTS or not valid_port or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
        raise WorkflowError("INVALID_ORIGIN", "Use an official AlphaGBM HTTPS origin.")
    return value


def fetch_json(method, path, *, authenticated=False, body=None, idempotency_key=None, timeout=45):
    headers = {"Accept": "application/json", "User-Agent": "AlphaGBM-Skills/3"}
    if authenticated:
        key = os.environ.get("ALPHAGBM_API_KEY", "").strip()
        if not key or "\n" in key or "\r" in key:
            raise WorkflowError("AUTH_REQUIRED", "Configure ALPHAGBM_API_KEY from your account. Never paste it into a chat.")
        headers["Authorization"] = f"Bearer {key}"
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key
    encoded = json.dumps(body, allow_nan=False).encode() if body is not None else None
    if encoded is not None:
        headers["Content-Type"] = "application/json"
    request = Request(base_url() + path, data=encoded, headers=headers, method=method)
    try:
        with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise WorkflowError("RESPONSE_TOO_LARGE", "The response exceeded the safe size limit.")
        payload = json.loads(raw, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
    except HTTPError as error:
        editorial_error = editorial_http_error(error, path) if method == 'GET' else None
        if editorial_error:
            raise editorial_error from None
        codes = {401: "AUTH_REQUIRED", 402: "QUOTA_REQUIRED", 403: "ACCESS_DENIED", 404: "NOT_FOUND", 429: "RATE_LIMITED"}
        code = codes.get(error.code, "HTTP_ERROR")
        details = {"httpStatus": error.code, "retryAfter": error.headers.get("Retry-After") if error.headers else None}
        raise WorkflowError(code, "AlphaGBM rejected the request. Check account access or retry later; no automatic retry was made.", details) from None
    except (URLError, TimeoutError, OSError):
        raise WorkflowError("NETWORK_ERROR", "Request did not complete. A submitted paid request may still run; do not submit it again blindly.") from None
    except (ValueError, UnicodeError):
        raise WorkflowError("INVALID_RESPONSE", "AlphaGBM did not return valid JSON.") from None
    if not isinstance(payload, dict) or payload.get("success") is False or payload.get("error"):
        raise WorkflowError("UPSTREAM_ERROR", "AlphaGBM returned an unsuccessful or invalid response.")
    return payload


def symbol(value):
    value = value.upper()
    if not TICKER.fullmatch(value):
        raise argparse.ArgumentTypeError("Use an explicit supported ticker, including its market suffix when needed.")
    return value


def limit(value):
    count = int(value)
    if not 1 <= count <= 10:
        raise argparse.ArgumentTypeError("Choose 1 to 10 items.")
    return count


def paid(args):
    if not args.confirm_usage:
        raise WorkflowError("CONFIRM_USAGE", "This action uses your AlphaGBM allowance. Obtain user approval, then pass --confirm-usage.")


def dividend(args):
    contract = fetch_json(
        'GET', '/api/v1/dividend/workflow-contract?' + urlencode({'ticker': args.ticker})
    )
    instrument = contract.get('instrument')
    if (contract.get('contractVersion') != 'dividend-opportunities.v1'
            or not isinstance(instrument, dict)
            or instrument.get('type') != 'stock'
            or instrument.get('market') not in ('hk', 'a')
            or not TICKER.fullmatch(str(instrument.get('symbol', '')))):
        raise WorkflowError(
            'WORKFLOW_UNAVAILABLE',
            'The selected server does not support the dividend workflow. No analysis request was sent.',
        )
    result = fetch_json(
        'POST',
        '/api/v1/dividend/score?lang=' + args.lang,
        authenticated=True,
        body={'ticker': args.ticker},
        timeout=90,
    )
    data = result.get('data')
    if (result.get('success') is not True or not isinstance(data, dict)
            or data.get('contractVersion') != 'dividend-opportunities.v1'
            or data.get('instrument') != instrument
            or data.get('status') not in ('ready', 'partial')
            or not REVISION.fullmatch(str(data.get('resultId', '')))
            or not isinstance(data.get('missingData'), list)
            or not isinstance(data.get('score'), dict)):
        raise WorkflowError(
            'INVALID_WORKFLOW_RESPONSE',
            'The server did not return the requested dividend workflow. Do not automatically retry a charged request.',
        )
    return result


def strategy(args, name, body):
    """Run one versioned strategy workflow after a key-free contract check."""
    query = {'strategy': name}
    if getattr(args, 'ticker', None):
        query['ticker'] = args.ticker
    contract = fetch_json(
        'GET', '/api/v1/strategies/workflow-contract?' + urlencode(query)
    )
    if (contract.get('contractVersion') != 'strategy-workflows.v1'
            or contract.get('strategy') != name
            or contract.get('endpoint') != '/api/v1/strategies/run'):
        raise WorkflowError(
            'WORKFLOW_UNAVAILABLE',
            'The selected server does not support this strategy workflow. No analysis request was sent.',
        )
    if getattr(args, 'ticker', None):
        if contract.get('ticker') != args.ticker:
            raise WorkflowError('WORKFLOW_UNAVAILABLE', 'The server returned a different strategy instrument. No analysis request was sent.')
        body['ticker'] = args.ticker
    body['strategy'] = name
    result = fetch_json(
        'POST', '/api/v1/strategies/run?lang=' + args.lang,
        authenticated=True,
        body=body,
        timeout=90,
    )
    data = result.get('data')
    if (result.get('success') is not True or not isinstance(data, dict)
            or data.get('contractVersion') != 'strategy-workflows.v1'
            or data.get('strategy') != name
            or data.get('status') not in ('ready', 'partial')
            or not REVISION.fullmatch(str(data.get('resultId', '')))
            or not isinstance(data.get('missingData'), list)):
        raise WorkflowError(
            'INVALID_WORKFLOW_RESPONSE',
            'The server did not return the requested strategy workflow. Do not automatically retry a charged request.',
        )
    return result


def read_transactions(path):
    try:
        payload = json.loads(Path(path).read_text())
    except (OSError, UnicodeError, ValueError) as error:
        raise WorkflowError('INVALID_TRANSACTIONS_FILE', f'Could not read disclosed transactions: {error}') from None
    if not isinstance(payload, list) or not payload:
        raise WorkflowError('INVALID_TRANSACTIONS_FILE', 'The transactions file must contain a non-empty JSON array.')
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            raise WorkflowError('INVALID_TRANSACTIONS_FILE', f'Entry {index + 1} must be an object.')
        try:
            disclosed = item.get('date')
            if not isinstance(disclosed, str) or datetime.strptime(disclosed, '%Y-%m-%d').strftime('%Y-%m-%d') != disclosed:
                raise ValueError()
        except (TypeError, ValueError):
            raise WorkflowError('INVALID_TRANSACTIONS_FILE', f'Entry {index + 1} requires date in YYYY-MM-DD format.') from None
        amount = item.get('value')
        source = item.get('source')
        if item.get('side') not in ('buy', 'sell') or not isinstance(source, str) or not source.strip() or isinstance(amount, bool) or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount <= 0:
            raise WorkflowError('INVALID_TRANSACTIONS_FILE', f'Entry {index + 1} requires side=buy/sell, source and a positive finite numeric value.')
    return payload


def radar(args):
    payload = fetch_json("GET", "/api/homepage/opportunities").get("data")
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise WorkflowError("INVALID_RESPONSE", "Opportunity feed is unavailable.")
    items = []
    for item in payload["items"]:
        if not isinstance(item, dict) or item.get("kind") != "stock" or item.get("stockRecommendationEligible") is not True:
            continue
        if args.market != "ALL" and item.get("market") != args.market:
            continue
        report = item.get("stockOpportunityScore")
        if not isinstance(report, dict) or item.get('stockScoreState') != 'complete':
            continue
        score = report.get('score')
        if (isinstance(score, bool) or not isinstance(score, (float, int)) or not math.isfinite(score)
                or not 0 <= score <= 100 or report.get('availability') != 'complete'
                or report.get('symbol') != item.get('symbol') or report.get('market') != item.get('market')
                or report.get('recommendationEligible') is not True
                or not isinstance(report.get('method'), str) or not report['method'].startswith('stock-opportunity-')
                or not re.fullmatch(r'[a-f0-9]{64}', str(report.get('snapshotId', '')))):
            continue
        try:
            observed = datetime.fromisoformat(report['asOf'].replace('Z', '+00:00'))
            expires = datetime.fromisoformat(report['expiresAt'].replace('Z', '+00:00'))
            if observed.tzinfo is None or expires.tzinfo is None or not observed <= datetime.now(timezone.utc) < expires:
                continue
        except (KeyError, ValueError, TypeError, AttributeError):
            continue
        items.append({**{key: value for key, value in item.items() if key not in ('points', 'score')},
                      'score': score, 'scoreBasis': report['method']})
    items.sort(key=lambda item: (-item["score"], item.get("symbol", "")))
    return {"state": payload.get("state"), "generatedAt": payload.get("generatedAt"), "partial": payload.get("partial"), "refreshFailed": payload.get("refreshFailed"), "availableCandidates": len(items), "items": items[:args.limit], "scoreBasis": "published_stock_opportunity_score"}


def research(args):
    if args.slug:
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.slug):
            raise WorkflowError("INVALID_SLUG", "Use the slug returned by the published research catalogue.")
        result = fetch_json("GET", f"/api/insights/catalogue/{quote(args.slug)}?lang={args.lang}")
        if result.get("slug") != args.slug:
            raise WorkflowError("INVALID_RESPONSE", "The article response does not match the requested identity.")
        validate_catalogue_workflows([result], args.lang)
        return result
    params = {"collection": args.collection, "lang": args.lang, "limit": args.limit, "sort": "date"}
    if args.query:
        params["q"] = args.query[:160]
    if args.view:
        if args.collection != "news":
            raise WorkflowError("INVALID_VIEW", "Institutional views/news filters require --collection news.")
        params["view"] = args.view
    result = fetch_json("GET", "/api/insights/catalogue?" + urlencode(params))
    if not isinstance(result.get("articles"), list):
        raise WorkflowError("INVALID_RESPONSE", "Published research catalogue is unavailable.")
    validate_catalogue_workflows(result['articles'], args.lang)
    return result


def validate_catalogue_workflows(articles, language):
    for article in articles:
        if not isinstance(article, dict):
            raise WorkflowError('INVALID_RESPONSE', 'The public catalogue contains an invalid article.')
        if article.get('workflow') is None:
            continue
        revision = article.get('revision')
        declared = declared_workflow(article['workflow'], article.get('slug'), language, revision)
        if type(revision) is not int or not declared:
            raise WorkflowError('INVALID_EDITORIAL_WORKFLOW', 'The declared workflow does not match this public article, language or revision.')
        article['workflow'] = declared


def checked_task(payload, expected_id=None):
    task = payload.get("data")
    if not isinstance(task, dict) or task.get("contractVersion") != "research-task.v1" or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", str(task.get("taskId", ""))):
        raise WorkflowError("INVALID_TASK", "Missing canonical research task identity.")
    if expected_id and task["taskId"] != expected_id:
        raise WorkflowError("INVALID_TASK", "Task identity changed while polling.")
    if task.get("status") not in {"pending", "processing", "completed", "failed", "canceled"}:
        raise WorkflowError("INVALID_TASK", "Unknown research task status.")
    if task["status"] == "completed":
        result = task.get("result")
        if not isinstance(result, dict) or result.get("contractVersion") != "quick-validation-result.v2" or not all(REVISION.fullmatch(str(task.get(field, ""))) for field in ("resultRevision", "evidenceRevision")):
            raise WorkflowError("INVALID_TASK", "Completed task is missing versioned evidence.")
    return task


def news(args):
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', args.slug) or len(args.slug) > 255:
        raise WorkflowError('INVALID_SLUG', 'Select a slug from the published news catalogue.')
    params = {'lang': args.lang}
    if args.revision is not None:
        if not 1 <= args.revision <= 2147483647:
            raise WorkflowError('INVALID_REVISION', 'Use a positive published revision number.')
        params['revision'] = args.revision
    result = fetch_json('GET', '/api/insights/catalogue/' + quote(args.slug) + '/news-impact?' + urlencode(params))
    data = result.get('data')
    if not isinstance(data, dict):
        raise WorkflowError('INVALID_NEWS_WORKFLOW', 'The server does not provide the versioned news evidence workflow.')
    article = data.get('article')
    if (result.get('success') is not True or data.get('contractVersion') != 'news-impact.v1'
            or data.get('status') != 'partial' or data.get('language') != args.lang
            or not REVISION.fullmatch(str(data.get('resultId', '')))
            or not isinstance(article, dict) or article.get('slug') != args.slug
            or type(article.get('revision')) is not int or article['revision'] < 1
            or article.get('category') not in ('earnings', 'announcement', 'industry-news')
            or not isinstance(article.get('summary'), str) or not article['summary'].strip()
            or (args.revision is not None and article['revision'] != args.revision)
            or data.get('newsVerified') is not False or data.get('impactEstablished') is not False
            or any(not isinstance(data.get(field), list) for field in ('sources', 'reportedFacts', 'publishedImpactAnalysis',
                       'publishedUncertainties', 'verificationNodes', 'missingData', 'nextChecks'))):
        raise WorkflowError('INVALID_NEWS_WORKFLOW', 'News identity, revision or evidence boundaries did not match. No paid call was made.')
    return result


def report(args):
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', args.slug) or len(args.slug) > 255:
        raise WorkflowError('INVALID_SLUG', 'Select a slug from the published research catalogue.')
    params = {'lang': args.lang}
    if args.revision is not None:
        if not 1 <= args.revision <= 2147483647:
            raise WorkflowError('INVALID_REVISION', 'Use a positive published revision number.')
        params['revision'] = args.revision
    result = fetch_json('GET', '/api/insights/catalogue/' + quote(args.slug) + '/report-breakdown?' + urlencode(params))
    data = result.get('data')
    if not isinstance(data, dict):
        raise WorkflowError('INVALID_REPORT_WORKFLOW', 'The server does not provide a versioned report breakdown.')
    document = data.get('report')
    access = data.get('access')
    ratings = data.get('originalRatings')
    verification = data.get('verification')
    if (result.get('success') is not True or data.get('contractVersion') != 'report-breakdown.v1'
            or data.get('status') != 'partial' or data.get('language') != args.lang
            or data.get('kind') not in ('owned_research', 'institutional_summary', 'owned_research_summary')
            or not REVISION.fullmatch(str(data.get('resultId', '')))
            or not isinstance(document, dict) or document.get('slug') != args.slug
            or type(document.get('revision')) is not int or document['revision'] < 1
            or any(not isinstance(document.get(field), str) or not document[field].strip() for field in ('title', 'summary'))
            or (args.revision is not None and document['revision'] != args.revision)
            or not isinstance(ratings, dict) or ratings.get('currentRecommendation') is not False
            or ratings.get('targetPriceIsForecast') is not True or not isinstance(ratings.get('sectionIds'), list)
            or not isinstance(verification, dict) or verification.get('independentlyChecked') is not False
            or verification.get('automaticMonitoring') is not False or not isinstance(verification.get('sectionIds'), list)
            or not isinstance(access, dict) or access.get('basis') != 'existing_public_research_only'
            or any(access.get(field) is not False for field in ('analysisCharge', 'privateArchiveIncluded', 'paidAnalysisIncluded'))
            or any(not isinstance(data.get(field), list) for field in ('sources', 'sections', 'symbols', 'missingData', 'limitations'))):
        raise WorkflowError('INVALID_REPORT_WORKFLOW', 'Report identity, revision or access boundaries did not match. No paid call was made.')
    return result


def verify(args):
    deadline = time.monotonic() + args.timeout
    if args.resume:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", args.resume):
            raise WorkflowError("INVALID_TASK", "Invalid task ID.")
        task = checked_task(fetch_json("GET", f"/api/v1/validation/tasks/{args.resume}", authenticated=True, timeout=min(args.timeout, 30)), args.resume)
    else:
        paid(args)
        if not args.ticker or not re.fullmatch(r"[A-Z][A-Z0-9.-]{0,14}", args.ticker) or not args.prompt or not args.idempotency_key or not re.fullmatch(r"[A-Za-z0-9:_-]{8,128}", args.idempotency_key):
            raise WorkflowError("INVALID_INPUT", "Provide a US ticker, a claim and a stable 8–128 character idempotency key.")
        instrument = {"type": "option" if args.option else "stock", "symbol": args.ticker}
        if args.option:
            if not re.fullmatch(r"[A-Z0-9.]{1,6}\d{6}[CP]\d{8}", args.option):
                raise WorkflowError("INVALID_OPTION", "Provide the exact compact OCC symbol; never infer expiry or strike.")
            instrument["optionIdentifier"] = args.option
        task = checked_task(fetch_json("POST", "/api/v1/validation/tasks", authenticated=True, body={"prompt": args.prompt, "instrument": instrument}, idempotency_key=args.idempotency_key, timeout=min(args.timeout, 60)))
    while task["status"] in {"pending", "processing"}:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise WorkflowError("STILL_PROCESSING", "Resume this task ID instead of submitting another paid task.", {"taskId": task["taskId"], "status": task["status"], "usageReceipt": task.get("usageReceipt")})
        time.sleep(min(2, remaining))
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            continue
        try:
            updated = fetch_json("GET", f"/api/v1/validation/tasks/{task['taskId']}", authenticated=True, timeout=min(remaining, 30))
        except WorkflowError as error:
            error.details["taskId"] = task["taskId"]
            raise
        task = checked_task(updated, task["taskId"])
    if task["status"] != "completed":
        raise WorkflowError("TASK_NOT_COMPLETED", "Check the authoritative task status and usage receipt; do not assume a refund.", task)
    return task


def review(args):
    engine_path = Path(__file__).with_name('review_engine.py')
    specification = importlib.util.spec_from_file_location('alphagbm_local_review', engine_path)
    engine = importlib.util.module_from_spec(specification)
    try:
        specification.loader.exec_module(engine)
    except (OSError, ImportError):
        raise WorkflowError('REVIEW_ENGINE_UNAVAILABLE', 'Reinstall the complete Skill package; the bundled review engine is missing.') from None

    def unique_fields(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate JSON field.')
            result[key] = value
        return result

    def read_snapshot(path):
        try:
            descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_NONBLOCK', 0))
            with os.fdopen(descriptor, 'rb') as stream:
                if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    raise ValueError('Expected a regular file.')
                raw = stream.read(engine.MAX_BYTES + 1)
            if len(raw) > engine.MAX_BYTES:
                raise ValueError('File is too large.')
            return json.loads(raw, object_pairs_hook=unique_fields,
                              parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON.')))
        except (OSError, ValueError, UnicodeError, RecursionError):
            raise WorkflowError('INVALID_REVIEW_FILE', 'Use an authorized local regular JSON file within the 2 MB limit. No file was uploaded.') from None

    try:
        data = engine.compare_results(read_snapshot(args.baseline), read_snapshot(args.current), language=args.lang)
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        raise WorkflowError('INCOMPARABLE_REVIEW', 'Snapshots are unsupported, inconsistent, reversed or do not share a comparable identity. No history was fabricated or uploaded.') from None
    return {'success': True, 'data': data}


def parser():
    root = argparse.ArgumentParser(description="AlphaGBM research workflows. No trades, no implicit retries, no demo fallback.")
    commands = root.add_subparsers(dest="command", required=True)
    radar_parser = commands.add_parser("radar")
    radar_parser.add_argument("--market", choices=["US", "HK", "CN", "ALL"], default="US")
    radar_parser.add_argument("--limit", type=limit, default=5)
    reader = commands.add_parser("research")
    reader.add_argument("--collection", choices=["research", "news"], default="research")
    reader.add_argument("--view", choices=["research", "news"])
    reader.add_argument("--lang", choices=["zh", "en"], default="en")
    reader.add_argument("--query")
    reader.add_argument("--slug")
    reader.add_argument("--limit", type=limit, default=3)
    news_reader = commands.add_parser('news')
    news_reader.add_argument('--slug', required=True)
    news_reader.add_argument('--lang', choices=['zh', 'en'], default='en')
    news_reader.add_argument('--revision', type=int)
    report_reader = commands.add_parser('report')
    report_reader.add_argument('--slug', required=True)
    report_reader.add_argument('--lang', choices=['zh', 'en'], default='en')
    report_reader.add_argument('--revision', type=int)
    review_parser = commands.add_parser('review')
    review_parser.add_argument('--baseline', required=True)
    review_parser.add_argument('--current', required=True)
    review_parser.add_argument('--lang', choices=['zh', 'en'], default='en')
    for name in ("stock", "options"):
        sub = commands.add_parser(name)
        sub.add_argument("ticker", type=symbol)
        sub.add_argument("--confirm-usage", action="store_true")
        sub.add_argument("--workflow", action="store_true")
        sub.add_argument("--lang", choices=['zh', 'en'], default='en')
        if name == "stock":
            sub.add_argument("--style", choices=["quality", "value", "growth", "momentum", "balanced"], default="quality")
        else:
            sub.add_argument("--strategy", choices=["all", "sell_put", "sell_call", "buy_put", "buy_call"], default="all")
            sub.add_argument("--expiry")
            sub.add_argument("--limit", type=limit, default=3)
    dividend_parser = commands.add_parser('dividend')
    dividend_parser.add_argument('ticker', type=symbol)
    dividend_parser.add_argument('--confirm-usage', action='store_true')
    dividend_parser.add_argument('--lang', choices=['zh', 'en'], default='en')
    momentum_parser = commands.add_parser('momentum')
    momentum_parser.add_argument('ticker', type=symbol)
    momentum_parser.add_argument('--confirm-usage', action='store_true')
    momentum_parser.add_argument('--lang', choices=['zh', 'en'], default='en')
    etf_parser = commands.add_parser('etf')
    etf_parser.add_argument('ticker', type=symbol)
    etf_parser.add_argument('--confirm-usage', action='store_true')
    etf_parser.add_argument('--lang', choices=['zh', 'en'], default='en')
    grid_parser = commands.add_parser('grid')
    grid_parser.add_argument('--ticker', type=symbol)
    grid_parser.add_argument('--lower-price', type=float, required=True)
    grid_parser.add_argument('--upper-price', type=float, required=True)
    grid_parser.add_argument('--current-price', type=float, required=True)
    grid_parser.add_argument('--capital', type=float, required=True)
    grid_parser.add_argument('--grid-count', type=int, default=10)
    grid_parser.add_argument('--confirm-usage', action='store_true')
    grid_parser.add_argument('--lang', choices=['zh', 'en'], default='en')
    dca_parser = commands.add_parser('dca')
    dca_parser.add_argument('--ticker', type=symbol)
    dca_parser.add_argument('--contribution', type=float, required=True)
    dca_parser.add_argument('--periods', type=int, default=12)
    dca_parser.add_argument('--frequency', choices=['weekly', 'biweekly', 'monthly'], default='monthly')
    dca_parser.add_argument('--budget', type=float)
    dca_parser.add_argument('--price-path', help='Optional comma-separated observed prices for each period.')
    dca_parser.add_argument('--confirm-usage', action='store_true')
    dca_parser.add_argument('--lang', choices=['zh', 'en'], default='en')
    smart_parser = commands.add_parser('smart-money')
    smart_parser.add_argument('--ticker', type=symbol)
    smart_parser.add_argument('--transactions-file', required=True)
    smart_parser.add_argument('--confirm-usage', action='store_true')
    smart_parser.add_argument('--lang', choices=['zh', 'en'], default='en')
    snapshot = commands.add_parser("snapshot")
    snapshot.add_argument("ticker", type=symbol)
    validation = commands.add_parser("verify")
    validation.add_argument("ticker", nargs="?", type=symbol)
    validation.add_argument("--prompt")
    validation.add_argument("--option")
    validation.add_argument("--idempotency-key")
    validation.add_argument("--resume")
    validation.add_argument("--confirm-usage", action="store_true")
    validation.add_argument("--timeout", type=int, choices=range(5, 301), default=180, metavar="5..300")
    return root


def execute(args):
    if args.command == "radar":
        return radar(args)
    if args.command == "research":
        return research(args)
    if args.command == 'news':
        return news(args)
    if args.command == 'report':
        return report(args)
    if args.command == 'review':
        return review(args)
    if args.command == "verify":
        return verify(args)
    if args.command == "snapshot":
        return fetch_json("GET", f"/api/options/snapshot/{quote(args.ticker)}", authenticated=True)
    paid(args)
    if args.command == 'dividend':
        return dividend(args)
    if args.command == 'momentum':
        return strategy(args, 'momentum', {})
    if args.command == 'etf':
        return strategy(args, 'etf', {})
    if args.command == 'grid':
        return strategy(args, 'grid', {
            'lowerPrice': args.lower_price,
            'upperPrice': args.upper_price,
            'currentPrice': args.current_price,
            'capital': args.capital,
            'gridCount': args.grid_count,
        })
    if args.command == 'dca':
        body = {
            'contribution': args.contribution,
            'periods': args.periods,
            'frequency': args.frequency,
        }
        if args.budget is not None:
            body['budget'] = args.budget
        if args.price_path:
            try:
                body['pricePath'] = [float(value.strip()) for value in args.price_path.split(',') if value.strip()]
            except ValueError:
                raise WorkflowError('INVALID_PRICE_PATH', 'Use comma-separated numeric prices, one per period.') from None
        return strategy(args, 'dca', body)
    if args.command == 'smart-money':
        body = {'transactions': read_transactions(args.transactions_file)}
        return strategy(args, 'smart_money', body)
    if args.command == "stock":
        path = '/api/stock/analyze-sync'
        if args.workflow:
            contract = fetch_json('GET', '/api/stock/workflow-contract?' + urlencode({'ticker': args.ticker}))
            if (contract.get('contractVersion') != 'stock-opportunities.v1'
                    or not isinstance(contract.get('instrument'), dict)
                    or contract['instrument'].get('type') != 'stock'
                    or contract['instrument'].get('market') not in ('US', 'HK', 'CN')
                    or not isinstance(contract['instrument'].get('symbol'), str)
                    or not TICKER.fullmatch(contract['instrument']['symbol'])):
                raise WorkflowError('WORKFLOW_UNAVAILABLE', 'The selected server does not support the stock workflow. No analysis request was sent.')
            path += '?format=workflow&lang=' + args.lang
        result = fetch_json("POST", path, authenticated=True, body={"ticker": args.ticker, "style": args.style}, timeout=90)
        if not isinstance(result.get("data"), dict) or not result["data"]:
            raise WorkflowError("INVALID_RESPONSE", "The stock analysis has no research data.")
        if args.workflow:
            data = result['data']
            if (result.get('success') is not True or data.get('contractVersion') != 'stock-opportunities.v1'
                    or data.get('instrument') != contract['instrument']
                    or not REVISION.fullmatch(str(data.get('resultId', '')))
                    or data.get('status') not in ('ready', 'partial')):
                raise WorkflowError('INVALID_WORKFLOW_RESPONSE', 'The server did not return the requested stock workflow. Do not retry a charged request automatically.')
        return result
    body = {"ticker": args.ticker, "strategy": args.strategy, "top_n": args.limit}
    if args.expiry:
        try:
            datetime.strptime(args.expiry, "%Y-%m-%d")
        except ValueError:
            raise WorkflowError("INVALID_EXPIRY", "Use a valid YYYY-MM-DD expiry.") from None
        body["expiry_date"] = args.expiry
    path = '/api/v1/options/score'
    if args.workflow:
        contract = fetch_json('GET', '/api/v1/options/workflow-contract?' + urlencode({'ticker': args.ticker}))
        instrument = contract.get('instrument')
        if (contract.get('contractVersion') != 'option-strategies.v1'
                or not isinstance(instrument, dict)
                or instrument.get('market') not in ('US', 'HK', 'CN')
                or instrument.get('currency') not in ('USD', 'HKD', 'CNY')
                or not TICKER.fullmatch(str(instrument.get('symbol', '')))):
            raise WorkflowError('WORKFLOW_UNAVAILABLE', 'The selected server does not support the options workflow. No analysis request was sent.')
        path += '?format=workflow&lang=' + args.lang
    result = fetch_json("POST", path, authenticated=True, body=body, timeout=90)
    if args.workflow:
        data = result.get('data')
        expected = ['sell_put', 'sell_call', 'buy_call', 'buy_put'] if args.strategy == 'all' else [args.strategy]
        if (result.get('success') is not True or not isinstance(data, dict)
                or data.get('contractVersion') != 'option-strategies.v1'
                or data.get('instrument') != instrument
                or data.get('status') != 'partial'
                or data.get('requestedStrategy') != args.strategy
                or (args.expiry and data.get('expiry') != args.expiry)
                or not REVISION.fullmatch(str(data.get('resultId', '')))
                or not isinstance(data.get('strategies'), dict)
                or set(data['strategies']) != set(expected)
                or any(not isinstance(data['strategies'][name], list) for name in expected)):
            raise WorkflowError('INVALID_WORKFLOW_RESPONSE', 'The server did not return the requested options workflow. Do not automatically retry a charged request.')
    elif args.strategy == 'all':
        groups = result.get('strategies')
        if not isinstance(groups, dict) or any(not isinstance(groups.get(name), list) for name in ('sell_put', 'sell_call', 'buy_call', 'buy_put')):
            raise WorkflowError('INVALID_RESPONSE', 'The response has no complete strategy groups.')
    elif not isinstance(result.get("recommendations"), list):
        raise WorkflowError("INVALID_RESPONSE", "The options response has no candidate list.")
    return result


def main():
    args = parser().parse_args()
    try:
        result = execute(args)
        print(json.dumps({"workflow": args.command, "retrievedAt": datetime.now(timezone.utc).isoformat(), "result": result}, ensure_ascii=False, allow_nan=False))
    except WorkflowError as error:
        print(json.dumps({"error": error.code, "message": error.message, "details": error.details}, ensure_ascii=False, allow_nan=False), file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
