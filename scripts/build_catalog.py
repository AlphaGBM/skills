"""Build self-contained product packages from the reviewed capability register."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
COMMON='''## Deliver a useful result
Open each user-invoked task with one short AlphaGBM introduction in the user's language, then a compact contents line for THIS task. Nested tool calls do not repeat the opening. Chinese: “AlphaGBM，把数据、基本面与市场情绪连接到你的研究。” English: “AlphaGBM connects data, fundamentals and market sentiment to your research.”

Default to concise HTML: conclusion or data overview, key metrics, a supported chart/comparison, dates and limitations, expandable evidence, next action. Use scripts/run.py --html for a safe data preview, then explain the useful findings briefly. Do not invent numerical charts. Deliver the actual HTML file using the host's available artifact tools; if unavailable, use concise Markdown without pretending a file or preview exists. JSON/CSV-only requests take precedence; keep branding outside machine-readable output. Never upload private results to a third-party renderer. See references/experience.md for access and delivery details.
'''
def main():
    check='--check' in sys.argv
    cat=json.loads((ROOT/'catalog/product.json').read_text())
    files={ROOT/'runtime/product-catalog.json':json.dumps(cat,ensure_ascii=False,indent=2)+'\n', ROOT/'catalog/catalog.json':json.dumps(cat,ensure_ascii=False,indent=2)+'\n'}
    rows=[]
    for x in cat['skills']:
        folder=ROOT/'skills'/x['id']
        command='guide' if x['mode']=='guide' else 'run '+x['id']
        if x['mode']=='stock' or x.get('dataset') in ('stock-market-data','options-chain','options-activity'): command+=' --ticker NVDA'
        if x.get('dataset') in ('options-chain','options-activity'): command+=' --expiry YYYY-MM-DD'
        if x.get('dataset')=='ndx-supplement': command+=' --operation status --request-id NDX-STATUS-REQUEST-ID'
        if x.get('dataset')=='prediction-market': command+=' --slug MARKET-SLUG'
        if x.get('dataset')=='commodity-quotes': command+=' --commodity GC=F'
        if x.get('dataset')=='ashare-filings': command+=' --ticker 600519 --category reports'
        if x.get('dataset')=='hk-filings': command+=' --ticker 0700.HK --from-date YYYY-MM-DD --to-date YYYY-MM-DD'
        if x['mode']=='portfolio': command+=' --ticker NVDA --expiry YYYY-MM-DD --portfolio-strategy cash_secured_put --strike STRIKE --cash CASH --contracts 1 --multiplier 100 --fees-total FEES'
        if x.get('dataset')=='earnings-calendar': command+=' --ticker AAPL --from-date YYYY-MM-DD --to-date YYYY-MM-DD'
        if x.get('dataset')=='supply-chain': command+=' --query AAPL'
        if x['mode']=='exact_option': command+=' --ticker NVDA --expiry YYYY-MM-DD --strike STRIKE --right PUT --strategy sell_put'
        text='---\nname: '+x['id']+'\ndescription: '+json.dumps(x['description'],ensure_ascii=False)+'\n---\n\n# '+x['name']['en']+' / '+x['name']['zh']+'\n\n'+x['purpose']+'\n\n## Availability\n'+x['boundary']+'\n\n'+COMMON+'\n## Execute\nResolve <skill-dir> to this complete installed directory. Read references/capability.json for exact scope.\n\n```bash\npython3 "<skill-dir>/scripts/run.py" '+command+' --lang en\n```\n\nUse --lang zh for Chinese. Add --query/--limit/--page only where supported; inspect --help. For account analysis, option combinations and account datasets, obtain approval for allowance consumption before adding --confirm-usage; do not run the example as a demo or retry a possibly charged failure. No key is needed for documented public reads. Configure account credentials securely in the environment, never in chat.\n\n'+x['instructions']+'\n\n## Purchase and account access\nUse `python3 "<skill-dir>/scripts/run.py" access '+x['id']+' --lang en` (or zh) for official account links. Prices, remaining allowance and discounts are not inferred. The pricing page is navigation, not a checkout session or proof of payment. Unreleased capabilities must not be sold as available. Existing authorized access should be reused. Do not request browser cookies, another user’s key or internal endpoints.\n'
        files[folder/'SKILL.md']=text
        files[folder/'references/capability.json']=json.dumps(x,ensure_ascii=False,indent=2)+'\n'
        files[folder/'references/experience.md']=(ROOT/'docs/EXPERIENCE.md').read_text()
        if x['mode']=='guide': files[folder/'references/installation.md']=(ROOT/'docs/INSTALLATION.md').read_text()
        for target,source in [('run.py','product.py'),('workflow.py','workflow.py'),('review_engine.py','review_engine.py'),('portfolio.py','portfolio.py'),('course.py','course.py'),('courses.json','courses.json')]:
            files[folder/'scripts'/target]=(ROOT/'runtime'/source).read_text()
        files[folder/'scripts/product-catalog.json']=json.dumps(cat,ensure_ascii=False,indent=2)+'\n'
        rows.append('| '+x['id']+' | '+x['name']['zh']+' | '+x['status']+' |')
    files[ROOT/'docs/CATALOG.md']='# Product capability register\n\nStatus describes scope, not a subscription promise. Unreleased packages explain the gap and refuse requests.\n\n| Skill | 任务 / Dataset | Status |\n|---|---|---|\n'+'\n'.join(rows)+'\n'
    bad=[]
    for path,value in files.items():
        if check:
            if not path.exists() or path.read_text()!=value:bad.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True,exist_ok=True);path.write_text(value)
    discovered=set(ROOT.glob('skills/*/SKILL.md'))
    expected={ROOT/'skills'/x['id']/'SKILL.md' for x in cat['skills']}
    if check and discovered!=expected:bad.append('skill discovery differs from catalogue')
    if bad:raise SystemExit('Generated files differ: '+', '.join(bad))
    print(('Checked' if check else 'Built')+' '+str(len(cat['skills']))+' packages')
if __name__=='__main__':main()
