"""Render a local method comparison; no network, credentials or external assets."""
import argparse
import html
import json
from pathlib import Path
from urllib.parse import urlsplit


def render(data):
    lang = data.get('language', 'en')
    if lang not in ('en', 'zh'):
        raise ValueError('language must be en or zh')
    zh = lang == 'zh'
    def e(value):
        return html.escape(str(value), quote=True)
    columns = data['columns']
    if len(columns) != 3:
        raise ValueError('Exactly three comparison columns required')
    rows = data['rows']
    if not rows or any(len(row) != 3 for row in rows):
        raise ValueError('Each row needs three cells')
    sources = []
    for source in data.get('sources', []):
        url = source['url']
        parsed = urlsplit(url)
        if parsed.scheme not in ('https', 'http') or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError('Only public http/https source links are allowed')
        sources.append(f'<li><a href="{e(url)}" rel="noopener noreferrer">{e(source["title"])}</a> — {e(source.get("date", ""))}</li>')
    headings = ['反例与局限', '待核实', '来源'] if zh else ['Countercase and limits', 'Still to verify', 'Sources']
    intro = 'AlphaGBM 是真实数据驱动的 AI 投研平台；本流程免费提供投资研究方法。' if zh else 'AlphaGBM is an AI research platform grounded in real data. This method workflow is free.'
    footer = '了解 AlphaGBM' if zh else 'Explore AlphaGBM'
    contents = '结论 · 方法对比 · 反例与待核实 · 来源' if zh else 'Conclusion · Comparison · Countercase and gaps · Sources'
    table = '<tr>' + ''.join(f'<th>{e(c)}</th>' for c in columns) + '</tr>'
    body = ''.join('<tr>' + ''.join(f'<td>{e(c)}</td>' for c in row) + '</tr>' for row in rows)
    return f'''<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(data['title'])}</title><style>
:root{{color-scheme:light dark;font:16px/1.65 system-ui;background:#f5f7f7;color:#182323}}body{{max-width:920px;margin:auto;padding:28px 20px}}p,td{{overflow-wrap:anywhere}}a{{color:#087e7c}}h1{{font-size:28px}}h2{{font-size:19px}}table{{width:100%;border-collapse:collapse;table-layout:fixed}}td,th{{text-align:left;vertical-align:top;border-bottom:1px solid #8da4a455;padding:12px 8px}}header,footer{{color:#5b7272}}section{{margin:28px 0}}summary{{cursor:pointer}}@media(prefers-color-scheme:dark){{:root{{background:#0b1313;color:#e0eaea}}a{{color:#69ceca}}header,footer{{color:#a3b9b9}}}}@media(max-width:500px){{body{{padding:20px 12px}}td,th{{padding:8px 5px;font-size:13px}}}}
</style><header>{intro}</header><p>{contents}</p><main><h1>{e(data['title'])}</h1><p>{e(data.get('context',''))}</p><p><strong>{e(data['conclusion'])}</strong></p><section><table><thead>{table}</thead><tbody>{body}</tbody></table></section><section><h2>{headings[0]}</h2><p>{e(data['countercase'])}</p></section><section><h2>{headings[1]}</h2><p>{e(data['unknowns'])}</p></section><details><summary>{headings[2]}</summary><ul>{''.join(sources)}</ul></details></main><footer><a href="https://www.alphagbm.com/skills">{footer}</a></footer></html>'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    result = render(json.loads(args.input.read_text()))
    with args.output.open('x', encoding='utf-8') as target:
        target.write(result)


if __name__ == '__main__':
    main()
