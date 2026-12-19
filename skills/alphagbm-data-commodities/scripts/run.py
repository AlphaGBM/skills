# coding: utf-8
"""Product task runner. Standard library only; public reads never attach a key."""
import argparse
import html
import json
import math
from datetime import date, datetime, timezone, timedelta
import re
from pathlib import Path
import sys
from urllib.parse import urlencode, urlparse
import workflow

ROOT = Path(__file__).resolve().parent

def catalogue():
    return json.loads((ROOT / 'product-catalog.json').read_text())

def access(language, skill=None):
    return {'status': 'navigation_only', 'requestedSkill': skill, 'purchaseCreated': False, 'capabilityPurchaseVerified': False, 'pricingUrl': 'https://www.alphagbm.com/' + language + '/pricing',
            'accountUrl': 'https://www.alphagbm.com/api-keys',
            'price': None, 'discount': None, 'remainingAllowance': None,
            'note': 'Check current account entitlements and checkout terms. No checkout or payment was created.'}

def run(args):
    cat = catalogue()
    if args.command == 'guide':
        return {'catalogue': {'version': cat['version'], 'skills': [{k:x[k] for k in ('id','name','status','boundary')} for x in cat['skills']]}, 'access': access(args.lang)}
    if args.command == 'access':
        item = next((x for x in cat['skills'] if x['id'] == args.skill), None)
        if item and item['mode'] in ('dataset','portfolio'):
            allowance = workflow.fetch_json('GET', '/api/v1/datasets/allowance', authenticated=True)
            if allowance.get('queryCost') != 1 or not all(isinstance(allowance.get(k), int) and not isinstance(allowance.get(k), bool) and allowance[k] >= 0 for k in ('freeRemaining', 'creditsRemaining')):
                raise workflow.WorkflowError('INVALID_RESPONSE', 'Account allowance could not be verified.')
            return {**access(args.lang, args.skill), 'status': 'account_allowance', 'queryUnits': 1,
                    'remainingAllowance': {'daily': allowance['freeRemaining'], 'credits': allowance['creditsRemaining']}}
        return access(args.lang, args.skill)
    item = next((x for x in cat['skills'] if x['id'] == args.skill), None)
    if item is None:
        raise workflow.WorkflowError('UNKNOWN_SKILL', 'Use a stable ID from the guide.')
    mode = item['mode']
    if mode == 'guide':
        return run(parser().parse_args(['guide','--lang',args.lang]))
    if mode == 'blocked':
        raise workflow.WorkflowError('CAPABILITY_NOT_RELEASED', item['boundary'], {'skill': item['id'], 'status': item['status']})
    if mode == 'portfolio':
        import portfolio
        return portfolio.run(args)
    if mode == 'course':
        import course
        return course.run(args,item)
    if mode == 'exact_option':
        return exact_option(args)
    if mode == 'stock':
        if not args.ticker:
            raise workflow.WorkflowError('INPUT_REQUIRED', 'Provide an explicit stock ticker and market suffix if needed.')
        command = ['stock', args.ticker, '--style', args.style, '--workflow', '--lang', args.lang]
        if args.confirm_usage:
            command.append('--confirm-usage')
        return workflow.execute(workflow.parser().parse_args(command))
    if mode == 'dataset':
        if not (item['dataset'] == 'ndx-supplement' and args.operation == 'status'):
            workflow.paid(args)
        if not args.request_id or not re.fullmatch(r'[A-Za-z0-9:_-]{8,128}', args.request_id):
            raise workflow.WorkflowError('REQUEST_ID_REQUIRED', 'Supply --request-id (8-128 letters, digits, colon, underscore or dash). Reuse it only for an identical retry.')
        if (args.slug and item['dataset'] != 'prediction-market') or (args.page != 1 and item['dataset'] != 'ashare-filings'):
            raise workflow.WorkflowError('INVALID_FILTER', 'Use --report-id or cursor pagination, not published-article slugs/page numbers.')
        body = {'dataset': item['dataset']}
        if item['dataset'] == 'ndx-supplement':
            if args.report_id or args.slug or args.expiry:
                raise workflow.WorkflowError('INVALID_FILTER', 'Use NDX operation filters, not reports or options.')
            fields = {'symbol': args.ticker, 'asOf': args.as_of, 'from': args.from_date,
                      'to': args.to_date, 'field': args.field, 'q': args.query, 'cursor': args.cursor}
            allowed = {'status': set(), 'constituents': {'asOf', 'q', 'cursor'},
                       'membership': {'symbol', 'cursor'}, 'changes': {'from', 'to', 'cursor'},
                       'observations': {'symbol', 'field', 'from', 'to', 'cursor'}}[args.operation]
            if any(value is not None and key not in allowed for key, value in fields.items()):
                raise workflow.WorkflowError('INVALID_FILTER', 'The filter does not apply to this NDX operation.')
            if args.operation in ('membership', 'observations') and not args.ticker:
                raise workflow.WorkflowError('INPUT_REQUIRED', 'Provide --ticker for membership or observations.')
            body['query'] = {'operation': args.operation}
            if args.operation != 'status':
                body['query']['limit'] = str(args.limit)
            body['query'].update({key: value for key, value in fields.items() if value is not None})
        elif item['dataset'] == 'research-reports':
            if args.report_id:
                if args.query or args.cursor:
                    raise workflow.WorkflowError('INVALID_FILTER', 'A report ID cannot be combined with search or cursor.')
                body['reportId'] = args.report_id
            else:
                if args.limit > 20:
                    raise workflow.WorkflowError('INVALID_LIMIT', 'Research pages contain at most 20 records.')
                body['query'] = {'limit': str(args.limit)}
                if args.query: body['query']['query'] = args.query
                if args.cursor: body['query']['cursor'] = args.cursor
        elif item['dataset'] == 'ashare-filings':
            if not args.ticker or args.query or args.report_id or args.cursor:
                raise workflow.WorkflowError('INVALID_FILTER','Provide a six-digit issuer ticker and filing category/page.')
            body['query'] = {'code':args.ticker,'category':args.category,'page':str(args.page)}
        elif item['dataset'] == 'hk-filings':
            if not args.ticker or not args.ticker.endswith('.HK') or not args.from_date or not args.to_date or args.query or args.report_id or args.cursor:
                raise workflow.WorkflowError('INPUT_REQUIRED','Provide an HK ticker and a date window of up to 31 days.')
            body['query'] = {'code':args.ticker[:-3].zfill(5),'from':args.from_date,'to':args.to_date}
        elif item['dataset'] == 'earnings-calendar':
            if not args.ticker or not args.from_date or not args.to_date or args.query or args.cursor or args.report_id:
                raise workflow.WorkflowError('INVALID_FILTER','Provide one US ticker and --from-date/--to-date, up to 31 days.')
            body['query'] = {'symbol':args.ticker,'from':args.from_date,'to':args.to_date}
        elif item['dataset'] == 'supply-chain':
            if args.report_id or bool(args.query) == bool(args.company_id):
                raise workflow.WorkflowError('INVALID_FILTER','Use a company search or one company ID, not both.')
            body['query'] = {'search':args.query} if args.query else {'companyId':args.company_id,'snapshot':args.snapshot or '', 'limit':str(args.limit),'direction':args.direction}
            if args.as_of:body['query']['date']=args.as_of
            if args.cursor:
                if args.query:raise workflow.WorkflowError('INVALID_FILTER','Search has no cursor; refine the company search.')
                body['query']['cursor']=args.cursor
        elif item['dataset'] == 'commodity-quotes':
            if not args.commodity or args.query or args.ticker or args.report_id or args.cursor:
                raise workflow.WorkflowError('INVALID_FILTER','Provide a supported --commodity symbol.')
            body['query'] = {'symbol':args.commodity}
        elif item['dataset'] == 'prediction-market':
            if not args.slug or args.query or args.cursor or args.report_id or args.ticker:
                raise workflow.WorkflowError('INVALID_FILTER','Provide one market --slug, not an event title or URL.')
            body['query'] = {'slug':args.slug}
        elif item['dataset'] in ('stock-market-data','options-chain','options-activity'):
            if not args.ticker or args.query or args.cursor or args.report_id:
                raise workflow.WorkflowError('INVALID_FILTER','Provide one ticker, not report search or pagination filters.')
            body['query'] = {'symbol': args.ticker}
            if item['dataset'] != 'stock-market-data':
                if not args.expiry:
                    raise workflow.WorkflowError('INPUT_REQUIRED','Provide the exact expiry.')
                body['query'].update(expiry=args.expiry,limit=str(args.limit))
            elif args.expiry:
                raise workflow.WorkflowError('INVALID_FILTER','Stock quotes do not take an option expiry.')
        elif args.query or args.cursor or args.report_id:
            raise workflow.WorkflowError('INVALID_FILTER', 'Market sentiment returns the three dated market backgrounds.')
        result = workflow.fetch_json('POST', '/api/v1/datasets/query', authenticated=True, body=body, idempotency_key=args.request_id)
        if result.get('contractVersion') != 'dataset-query.v1' or not isinstance(result.get('usage'), dict) or 'data' not in result:
            raise workflow.WorkflowError('INVALID_RESPONSE', 'Dataset receipt is missing. Do not retry with a new request ID.')
        return result
    if mode == 'opportunities' and args.asset == 'options':
        return option_opportunities(args)
    if mode == 'opportunities':
        return workflow.execute(workflow.parser().parse_args(['radar', '--market', args.market, '--limit', str(args.limit)]))
    if mode == 'editorial':
        if args.slug:
            if args.page != 1 or args.query:
                raise workflow.WorkflowError('INVALID_FILTER','A single article cannot use pagination or search filters.')
            result = workflow.execute(workflow.parser().parse_args(['research','--slug',args.slug,'--lang',args.lang]))
        else:
            params={'collection':item['collection'],'lang':args.lang,'limit':args.limit,'page':args.page,'sort':'date'}
            if item.get('view'):params['view']=item['view']
            if args.query:params['q']=args.query
            result=workflow.fetch_json('GET','/api/insights/catalogue?'+urlencode(params))
            if not isinstance(result.get('articles'),list):
                raise workflow.WorkflowError('INVALID_RESPONSE','Published article records are unavailable.')
            workflow.validate_catalogue_workflows(result['articles'],args.lang)
        records=[result] if args.slug else result['articles']
        for record in records:
            editorial=record.get('editorial') if isinstance(record,dict) else None
            if not isinstance(editorial,dict) or editorial.get('collection') != item['collection']:
                raise workflow.WorkflowError('CONTENT_SCOPE_MISMATCH','This article does not belong to the requested data collection.')
            if item.get('view')=='news' and editorial.get('category') in ('research-note','institutional-note'):
                raise workflow.WorkflowError('CONTENT_SCOPE_MISMATCH','This is an institutional view, not the requested news scope.')
        return {'scope':'published_content_only','data':result,'boundary':item['boundary']}
    path = item['endpoint']
    if mode == 'macro':
        path += '?' + urlencode({'page_size': args.limit, 'page': args.page, 'q': args.query or ''})
    data = workflow.fetch_json('GET', path)
    return {'scope': item['status'], 'data': data, 'boundary': item['boundary']}

def option_opportunities(args):
    if args.market not in ('ALL', 'US'):
        raise workflow.WorkflowError('MARKET_NOT_SUPPORTED', 'The published option opportunity feed currently covers US contracts.')
    source = workflow.fetch_json('GET', '/api/homepage/scheduled-market').get('data')
    if not isinstance(source, dict) or source.get('version') != 'scheduled-market.v1':
        raise workflow.WorkflowError('INVALID_RESPONSE', 'Scheduled homepage feed unavailable.')
    group = source.get('groups', {}).get('OPTIONS')
    if not isinstance(group, dict) or group.get('kind') != 'option' or not isinstance(group.get('items'), list):
        raise workflow.WorkflowError('INVALID_RESPONSE', 'Homepage option group unavailable.')
    def stamp(value):
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if parsed.tzinfo is None: raise ValueError('Timestamp needs timezone')
        return parsed
    now = datetime.now(timezone.utc)
    try:
        current = (source.get('enabled') is True and group.get('state') == 'ready'
                   and stamp(source['generatedAt']) <= stamp(source['serverTime']) <= now + timedelta(seconds=60)
                   and now < stamp(source['validUntil'])
                   and (group.get('nextUpdateAt') is None or now < stamp(group['nextUpdateAt']))
                   and stamp(group['asOf']) <= now)
    except (KeyError, ValueError, TypeError, AttributeError):
        current = False
    items=[]
    for row in group['items']:
        if not isinstance(row,dict): continue
        score,quote = row.get('currentScore'),row.get('scoreQuote')
        if not isinstance(score,dict) or not isinstance(quote,dict): continue
        if (score.get('method') != 'option-strategy-opportunity-v1'
                or score.get('model') != ('SPRV' if row.get('optionType') == 'put' else 'SCRV')
                or score.get('strategy') != ('cash_secured_put' if row.get('optionType') == 'put' else 'covered_call')
                or row.get('optionType') not in ('put','call')
                or row.get('scoreState') != 'complete' or row.get('scoreVerification') != 'matched_contract_session.v1'
                or score.get('availability') != 'complete' or score.get('contractId') != row.get('id')
                or not re.fullmatch('[a-f0-9]{64}', str(score.get('snapshotId','')))
                or any(quote.get(k) != row.get(k) for k in ('id','symbol','expiry','strike','optionType','tradingDate'))
                or type(score.get('score')) not in (int,float) or not math.isfinite(score['score']) or not 0 <= score['score'] <= 100): continue
        try:
            valid = current and stamp(quote['asOf']) <= stamp(quote['snapshotAt']) <= stamp(score['asOf']) <= now
            valid = valid and row['bidAskAsOf'] == quote['asOf'] and date.fromisoformat(row['expiry']) >= now.date()
        except (KeyError, ValueError, TypeError, AttributeError): valid=False
        if valid: items.append(row)
    items.sort(key=lambda row:(-row['currentScore']['score'],row['id']))
    return {'scope':'homepage_scheduled_option_candidates','state':group.get('state'),
            'status':'ready' if current else 'refresh_required','asOf':group.get('asOf'),
            'validUntil':source.get('validUntil'),'availableCandidates':len(items),
            'items':items[:args.limit], 'scoreBasis':'original_strategy_score_not_probability'}


def exact_option(args):
    if (not args.ticker or not args.expiry or args.right not in ('CALL', 'PUT')
            or args.strike is None or not math.isfinite(args.strike) or args.strike <= 0
            or args.strategy is None or not args.strategy.endswith(args.right.lower())):
        raise workflow.WorkflowError('INPUT_REQUIRED', 'Supply ticker, expiry, positive strike, CALL/PUT and a matching buy/sell strategy.')
    try:
        date.fromisoformat(args.expiry)
    except ValueError:
        raise workflow.WorkflowError('INVALID_EXPIRY', 'Use YYYY-MM-DD.') from None
    workflow.paid(args)
    contract = workflow.fetch_json('GET', '/api/v1/options/workflow-contract?' + urlencode({'ticker': args.ticker}))
    instrument = contract.get('instrument')
    if (contract.get('exactContract') is not True or contract.get('contractVersion') != 'option-strategies.v1'
            or not isinstance(instrument, dict) or instrument.get('market') not in ('US', 'HK', 'CN')
            or not workflow.TICKER.fullmatch(str(instrument.get('symbol', '')))):
        raise workflow.WorkflowError('WORKFLOW_UNAVAILABLE', 'Exact-contract analysis is not available on this server. No paid request was sent.')
    result = workflow.fetch_json('POST', '/api/v1/options/score?format=workflow&lang=' + args.lang,
        authenticated=True, timeout=90, body={'ticker': args.ticker, 'expiry_date': args.expiry,
        'strategy': args.strategy, 'top_n': 1, 'contract': {'strike': args.strike, 'right': args.right}})
    data = result.get('data') or {}
    groups = data.get('strategies') or {}
    rows = groups.get(args.strategy)
    if (result.get('success') is not True or data.get('contractVersion') != 'option-strategies.v1'
            or data.get('instrument') != instrument or data.get('expiry') != args.expiry
            or not workflow.REVISION.fullmatch(str(data.get('resultId', '')))
            or set(groups) != {args.strategy} or not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict)
            or rows[0].get('strike') != args.strike or rows[0].get('put_call') != args.right
            or rows[0].get('expiry') != args.expiry or rows[0].get('symbol') != instrument['symbol']):
        raise workflow.WorkflowError('INVALID_WORKFLOW_RESPONSE', 'Returned contract does not match. Preserve this result and do not automatically repeat the paid request.')
    return result


def render(value, language='en', title='AlphaGBM'):
    zh = language == 'zh'
    esc = lambda x: html.escape(str(x), quote=True)
    intro = 'AlphaGBM，把数据、基本面与市场情绪连接到你的研究。' if zh else 'AlphaGBM connects data, fundamentals and market sentiment to your research.'
    labels = ['概览', '数据与依据', '账户与下一步'] if zh else ['Overview', 'Data and evidence', 'Account and next steps']
    # Render values as text, never source HTML, scripts, or URLs supplied by upstream content.
    def node(x, depth=0):
        if isinstance(x, dict):
            return '<dl>' + ''.join('<dt>'+esc(k)+'</dt><dd>'+node(v,depth+1)+'</dd>' for k,v in x.items()) + '</dl>'
        if isinstance(x, list):
            if x and all(isinstance(v,dict) for v in x) and depth < 4:
                keys=list(dict.fromkeys(k for row in x for k in row))
                return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(k)+'</th>' for k in keys)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+node(row.get(k),depth+1)+'</td>' for k in keys)+'</tr>' for row in x)+'</tbody></table></div>'
            return '<ul>'+''.join('<li>'+node(v,depth+1)+'</li>' for v in x)+'</ul>'
        if isinstance(x,str):
            u=urlparse(x)
            if u.scheme in ('https','http') and u.netloc and not u.username and not u.password:
                return '<a rel="noreferrer noopener" href="'+esc(x)+'">'+esc(u.netloc)+'</a>'
        return esc('—' if x is None else x)
    counts = len(value) if isinstance(value,(dict,list)) else 1
    overview = ('保留原始时间、范围与缺失值。' if zh else 'Original dates, scope and missing values are preserved.')
    next_label = '查看套餐与权益' if zh else 'View plans and access'
    nav = ''.join('<a href="#s'+str(i)+'">'+v+'</a>' for i,v in enumerate(labels))
    # Localize catalogue display without changing the original structured result.
    if isinstance(value,dict) and 'catalogue' in value:
        value={**value,'catalogue':{**value['catalogue'],'skills':[{**row,'name':row['name'][language]} for row in value['catalogue']['skills']]}}
    body=value.get('data',value) if isinstance(value,dict) else value
    preview_html=''
    if isinstance(value,dict) and value.get('strategy') in ('cash_secured_put','covered_call','put_credit_spread','collar'):
        fields=[('netPremium','净权利金','Net premium'),('requiredCash','所需现金','Required cash'),('requiredShares','所需正股','Required shares'),('maxLoss','到期最大损失','Maximum expiry loss'),('maxProfit','到期最大收益','Maximum expiry profit'),('breakEven','盈亏平衡','Break-even')]
        overview=('到期情景测算 · 买卖价仅作参考' if zh else 'Expiry scenarios · indicative bid/ask only')
        preview_html='<p>'+esc(value['symbol'])+' · '+esc(value['expiry'])+' · '+esc(value['status'])+' · '+esc(value.get('currency') or ('货币待核实' if zh else 'Currency unverified'))+'</p><div class="cards metrics">'
        for key,cn,en in fields:
            preview_html+='<article><small>'+esc(cn if zh else en)+'</small><h2>'+node(value.get(key))+'</h2></article>'
        preview_html+='</div>'
        points=value.get('scenarios',[])
        if points:
            max_x=max(p['expiryPrice'] for p in points)
            lo=min(0,min(p['profitLoss'] for p in points));hi=max(0,max(p['profitLoss'] for p in points))
            span=hi-lo or 1
            coords=' '.join(str(round(40+720*p['expiryPrice']/max_x,2))+','+str(round(230-190*(p['profitLoss']-lo)/span,2)) for p in points)
            zero=round(230-190*(0-lo)/span,2)
            chart_label='到期股价与盈亏' if zh else 'Expiry share price and profit/loss'
            preview_html+='<svg role="img" aria-label="'+chart_label+'" viewBox="0 0 800 270" style="width:100%;height:auto"><line x1="40" x2="760" y1="'+str(zero)+'" y2="'+str(zero)+'" stroke="currentColor" opacity=".3"/><polyline points="'+coords+'" fill="none" stroke="#169c98" stroke-width="4"/><text x="40" y="260" fill="currentColor">'+chart_label+'</text></svg>'+node([points[0],min(points,key=lambda p:abs(p['profitLoss'])),points[-1]])
        if value.get('missing'):preview_html+=node(value['missing'])
    elif isinstance(value,dict) and value.get('status')=='learning_guide':
        overview=value['nextStep']
        preview_html='<ol>'
        for chapter in value['chapters']:
            label={'public':('公开阅读','Public reading'),'sign_in':('登录后阅读','Sign in to read'),'membership':('会员章节','Membership chapter')}[chapter['access']][0 if zh else 1]
            preview_html+='<li><article><a href="'+esc(chapter['url'])+'">'+esc(chapter['title'])+'</a><p>'+str(chapter['minutes'])+(' 分钟 · ' if zh else ' min · ')+label+'</p></article></li>'
        preview_html+='</ol>'
    elif isinstance(body,dict) and isinstance(body.get('articles'),list):
        articles=body['articles']
        preview_html='<p>'+str(len(articles))+(' 条记录' if zh else ' records')+'</p>'
        if not articles:preview_html+='<p>'+('没有匹配的公开内容。' if zh else 'No matching published records.')+'</p>'
        if len(articles)>5:
            preview_html+='<p>'+('下方预览前5条；完整记录见数据与依据及JSON。' if zh else 'Previewing the first 5 records; all records are in evidence and JSON.')+'</p>'
        for article in articles[:5]:
            description=str(article.get('description',''))
            excerpt=description[:120 if zh else 240]
            if excerpt!=description:excerpt+='…'
            preview_html+='<article><h3>'+esc(article.get('title',''))+'</h3><p>'+esc(excerpt)+'</p><small>'+esc(article.get('published_at','—'))+'</small>'
            for source in article.get('sources',[]):
                preview_html+='<p>'+esc(source.get('name',''))+' · '+node(source.get('url'))+'</p>'
            preview_html+='</article>'
    elif isinstance(value,dict) and 'catalogue' in value:
        preview_html='<div class="cards">'
        for row in value['catalogue']['skills']:
            status=row['status']
            translations={'not_released':'尚未开放','public_preview':'公开预览','public_read':'公开读取','account_workflow':'账户分析','local':'本地指南','navigation':'课程导航'}
            preview_html+='<article><h3>'+esc(row['name'])+'</h3><span class="pill">'+esc(translations.get(status,status) if zh else status.replace('_',' '))+'</span></article>'
        preview_html+='</div>'
    else:
        preview=body
        if isinstance(body,dict) and isinstance(body.get('items'),list):
            preview=[{k:v for k,v in row.items() if k in ('title','summary','symbol','code','right','strike','bid','ask','volume','openInterest','date','publishedAt','documentUrl','market','asOf','published_at','status','score','source_name')} if isinstance(row,dict) else row for row in body['items'][:5]]
        preview_html=node(preview)
    purchase_note=('查看账户额度与当前套餐。' if zh else 'Check account allowance and current plans.')
    css = """
:root{color-scheme:light dark;--bg:#f5f8f8;--fg:#152c2e;--card:white;--line:#c8d9d9}
@media(prefers-color-scheme:dark){:root{--bg:#101b1d;--fg:#e2eeee;--card:#18282b;--line:#395355}}
*{box-sizing:border-box}main,section,article,details,dd{min-width:0}a,p,small,h3{overflow-wrap:anywhere}body{background:var(--bg);color:var(--fg);font:16px/1.6 system-ui;margin:0}
main{max-width:1050px;margin:auto;padding:28px 18px}header{border-top:5px solid #169c98}
h1{font-size:clamp(24px,5vw,38px)}nav{display:flex;gap:18px;flex-wrap:wrap}a{color:#168e8a}
section{background:var(--card);padding:22px;border:1px solid var(--line);border-radius:14px;margin:22px 0}
dt{font-weight:650}dd{margin:0 0 12px;overflow-wrap:anywhere}.scroll{overflow:auto}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:10px;text-align:left;border-bottom:1px solid var(--line);min-width:100px;vertical-align:top}
article{padding:16px 0;border-bottom:1px solid var(--line)}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:18px}ul{padding-left:22px}.pill{display:inline-block;border:1px solid var(--line);padding:6px 12px;border-radius:20px}summary{cursor:pointer}.metrics{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.metrics h2{margin:6px 0}.metrics article{padding:10px 0}@media(min-width:700px){.metrics{grid-template-columns:repeat(3,minmax(0,1fr))}}
"""
    return f'''<!doctype html><html lang="{language}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{esc(title)}</title><style>{css}</style><main><header><p>{intro}</p>
<h1>{esc(title)}</h1><nav>{nav}</nav></header>
<section id="s0"><h2>{labels[0]}</h2><p>{overview}</p>{preview_html}</section>
<section id="s1"><h2>{labels[1]}</h2><details><summary>{labels[1]}</summary>{node(value)}</details></section>
<section id="s2"><h2>{labels[2]}</h2><p>{purchase_note}</p><a href="https://www.alphagbm.com/{language}/pricing">{next_label}</a></section>
</main></html>'''

def parser():
    p=argparse.ArgumentParser(description='AlphaGBM product Skills. No demo substitution or automatic paid retries.')
    p.add_argument('command', choices=['guide','access','run'])
    p.add_argument('skill',nargs='?')
    p.add_argument('--lang',choices=['zh','en'],default='en')
    p.add_argument('--ticker',type=workflow.symbol)
    p.add_argument('--expiry');p.add_argument('--strike',type=float)
    p.add_argument('--right',choices=['CALL','PUT'])
    p.add_argument('--strategy',choices=['sell_put','sell_call','buy_put','buy_call'])
    p.add_argument('--portfolio-strategy',choices=['cash_secured_put','covered_call','put_credit_spread','collar'])
    p.add_argument('--protective-strike',type=float)
    p.add_argument('--cash',type=float);p.add_argument('--shares',type=float);p.add_argument('--cost-basis',type=float)
    p.add_argument('--contracts',type=int);p.add_argument('--multiplier',type=int);p.add_argument('--fees-total',type=float)
    p.add_argument('--operation',choices=['status','constituents','membership','changes','observations'],default='status')
    p.add_argument('--field')
    p.add_argument('--category',choices=['all','reports','guidance'],default='all')
    p.add_argument('--from-date');p.add_argument('--to-date');p.add_argument('--as-of')
    p.add_argument('--company-id');p.add_argument('--snapshot')
    p.add_argument('--direction',choices=['both','inbound','outbound'],default='both')
    p.add_argument('--commodity',choices=['GC=F','SI=F','HG=F','PL=F','CL=F','BZ=F','NG=F','ZC=F','ZW=F','ZS=F','KC=F','SB=F','CC=F','CT=F'])
    p.add_argument('--asset',choices=['stocks','options'],default='stocks')
    p.add_argument('--market',choices=['US','HK','CN','ALL'],default='ALL')
    p.add_argument('--style',choices=['quality','value','growth','momentum','balanced'],default='quality')
    p.add_argument('--limit',type=workflow.limit,default=5)
    p.add_argument('--page',type=int,default=1)
    p.add_argument('--chapter');p.add_argument('--query');p.add_argument('--slug')
    p.add_argument('--request-id');p.add_argument('--report-id');p.add_argument('--cursor')
    p.add_argument('--confirm-usage',action='store_true')
    p.add_argument('--html',type=Path,help='Write an HTML preview to a new file; JSON remains on stdout.')
    return p

def main():
    args=parser().parse_args()
    output = None
    result_emitted = False
    try:
        if not 1 <= args.page <= 1000: raise workflow.WorkflowError('INVALID_PAGE','Page must be positive.')
        # Reserve a new file before any potentially chargeable call. Includes dangling symlinks.
        if args.html:
            try: output = args.html.open('x',encoding='utf-8')
            except FileExistsError: raise workflow.WorkflowError('OUTPUT_EXISTS','Choose a new HTML output path before calling a service.') from None
        value=run(args)
        print(json.dumps(value,ensure_ascii=False,allow_nan=False))
        result_emitted = True
        if output:
            item = next((x for x in catalogue()['skills'] if x['id'] == args.skill), None)
            title = item['name'][args.lang] if item else 'AlphaGBM'
            output.write(render(value,args.lang,title))
    except workflow.WorkflowError as e:
        print(json.dumps({'error':e.code,'message':e.message,'details':e.details},ensure_ascii=False));return 1
    except (OSError,ValueError) as e:
        print(json.dumps({'error':'OUTPUT_OR_INPUT_ERROR','message':str(e),'retry':'Do not repeat a submitted paid operation; preserve the emitted JSON result.'}),file=sys.stderr if result_emitted else sys.stdout);return 1
    finally:
        if output:
            output.close()
            if not result_emitted: args.html.unlink(missing_ok=True)
    return 0

if __name__=='__main__':sys.exit(main())
