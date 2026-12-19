"""Four explicit positions, deterministic expiry payoff; no orders or inferred holdings."""
from datetime import date
import math
import workflow

STRATEGIES = ('cash_secured_put', 'covered_call', 'put_credit_spread', 'collar')


def number(value, name, positive=False):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or (positive and value == 0):
        raise workflow.WorkflowError('INVALID_POSITION', 'Supply a finite ' + name + (" > 0." if positive else " >= 0."))
    return value


def inputs(args):
    if not args.ticker or not args.expiry or args.portfolio_strategy not in STRATEGIES:
        raise workflow.WorkflowError('INPUT_REQUIRED', 'Supply ticker, expiry and one of the four --portfolio-strategy choices.')
    if date.fromisoformat(args.expiry) < date.today():
        raise workflow.WorkflowError('EXPIRED_CONTRACT', 'Use an unexpired position.')
    number(args.multiplier, 'contract multiplier', True)
    number(args.contracts, 'contracts', True)
    number(args.fees_total, 'total fees')
    number(args.cash, 'available cash')
    short = number(args.strike, 'short strike', True)
    strategy = args.portfolio_strategy
    legs = [{'right': 'PUT' if strategy in ('cash_secured_put','put_credit_spread') else 'CALL',
             'strike': short, 'side': 'sell'}]
    if strategy in ('put_credit_spread','collar'):
        long = number(args.protective_strike, 'protective put strike', True)
        if long >= short:
            raise workflow.WorkflowError('INVALID_POSITION', 'The protective put strike must be below the short strike.')
        legs.append({'right': 'PUT', 'strike': long, 'side': 'buy'})
    units = args.multiplier * args.contracts
    if strategy in ('covered_call','collar'):
        if number(args.shares, 'owned shares') < units:
            raise workflow.WorkflowError('INSUFFICIENT_SHARES', 'Owned shares must cover every short call; uncovered calls are not supported.')
        number(args.cost_basis, 'per-share stock cost basis', True)
    if strategy in ('cash_secured_put','put_credit_spread'):
        required = units * (short if strategy == 'cash_secured_put' else short-args.protective_strike) + args.fees_total
        if number(args.cash, 'available cash') < required:
            raise workflow.WorkflowError('INSUFFICIENT_CASH', 'Cash must cover the gross collateral plus fees before premium credit.')
    return legs


def evaluate(args, receipt, legs):
    chain = receipt.get('data', {})
    result = {'strategy': args.portfolio_strategy, 'symbol': args.ticker, 'expiry': args.expiry,
              'contracts': args.contracts, 'multiplier': args.multiplier, 'currency': chain.get('currency'), 'legs': [],
              'receipt': receipt, 'status': 'incomplete', 'missing': [],
              'valuationBasis': 'indicative_bid_for_sales_ask_for_purchases_not_execution_prices',
              'quoteAsOf': chain.get('quoteAsOf'), 'retrievedAt': chain.get('retrievedAt'),
              'feesTotal': args.fees_total,
              'assumptions': ['User-supplied contract multiplier and standard deliverable; adjusted contracts require verification.',
                              'Expiry payoff only; early assignment, dividends, exercise fees and funding costs are excluded.',
                              'Fees are user supplied. Only the covered share lot is included; excess cash/shares are excluded.']}
    if chain.get('symbol') != args.ticker or chain.get('expiry') != args.expiry:
        result['missing'].append('Matching chain identity'); return result
    premium = 0
    for leg in legs:
        matches = [r for r in chain.get('items',[]) if r.get('right') == leg['right'] and r.get('strike') == leg['strike']]
        if len(matches) != 1:
            result['missing'].append('Unique ' + leg['right'] + ' at ' + str(leg['strike'])); continue
        row = matches[0]
        bid, ask = row.get('bid'), row.get('ask')
        if (type(bid) not in (int,float) or type(ask) not in (int,float)
                or not math.isfinite(bid) or not math.isfinite(ask) or not 0 <= bid <= ask or ask <= 0):
            result['missing'].append('Valid bid/ask at ' + str(leg['strike'])); continue
        price = bid if leg['side'] == 'sell' else ask
        premium += price * (1 if leg['side'] == 'sell' else -1)
        result['legs'].append({**leg, 'bid':bid, 'ask':ask, 'indicativePremium':price})
    if result['missing']: return result
    units = args.multiplier * args.contracts
    net = premium * units - args.fees_total
    short, long = args.strike, args.protective_strike
    strategy = args.portfolio_strategy
    if strategy == 'put_credit_spread' and not 0 < net < (short-long)*units:
        result['missing'].append('A positive net credit below spread width'); return result
    def payoff(spot):
        value = net
        if strategy in ('covered_call','collar'): value += (spot-args.cost_basis)*units
        for leg in legs:
            intrinsic = max(0, spot-leg['strike']) if leg['right']=='CALL' else max(0, leg['strike']-spot)
            value += intrinsic*units*(1 if leg['side']=='buy' else -1)
        return round(value, 4)
    floor = long if strategy=='collar' else 0
    max_profit = payoff(short) if strategy in ('covered_call','collar') else net
    worst = payoff(floor)
    break_even = short-net/units if strategy in ('cash_secured_put','put_credit_spread') else args.cost_basis-net/units
    lower, upper = (long,short) if strategy in ('collar','put_credit_spread') else (0, short if strategy=='covered_call' else math.inf)
    if not lower <= break_even <= upper: break_even = None
    points = sorted({0, short*.5, short*.8, short, short*1.2, short*1.5, *([long] if long else []), *([break_even] if break_even is not None else [])})
    result.update(status='indicative', netPremium=round(net,4), maxProfit=round(max_profit,4),
                  maxLoss=round(max(0,-worst),4), breakEven=break_even,
                  requiredCash=(short if strategy=='cash_secured_put' else short-long)*units+args.fees_total if strategy in ('cash_secured_put','put_credit_spread') else max(0,-net),
                  requiredShares=units if strategy in ('covered_call','collar') else 0,
                  scenarios=[{'expiryPrice':round(p,4),'profitLoss':payoff(p)} for p in points])
    if strategy in ('covered_call','collar') and args.cash < max(0,-net):
        result['status'] = 'insufficient_cash'
        result['missing'].append('Cash to fund net debit including fees')
    return result


def run(args):
    legs = inputs(args)
    workflow.paid(args)
    import re
    if not args.request_id or not re.fullmatch(r'[A-Za-z0-9:_-]{8,128}',args.request_id):
        raise workflow.WorkflowError('REQUEST_ID_REQUIRED','Supply a stable --request-id for this exact quote request.')
    receipt = workflow.fetch_json('POST','/api/v1/datasets/query',authenticated=True,
        idempotency_key=args.request_id,body={'dataset':'options-chain','query':{
            'symbol':args.ticker,'expiry':args.expiry,'limit':'4',
            'strikes':','.join(str(x) for x in sorted({leg['strike'] for leg in legs}))}})
    if receipt.get('contractVersion') != 'dataset-query.v1' or not isinstance(receipt.get('usage'),dict):
        raise workflow.WorkflowError('INVALID_RESPONSE','Preserve this response; do not repeat with a new request ID.')
    return evaluate(args,receipt,legs)
