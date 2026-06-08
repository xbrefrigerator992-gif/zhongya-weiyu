import logging
from datetime import datetime
from pathlib import Path

from src.config import OUTPUT_DIR
from src.analysis.market_analysis import generate_full_analysis
from src.core.data_pipeline import load_products, load_reviews

logger = logging.getLogger("report")


REPORT_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  body {{ font-family: -apple-system, 'PingFang SC', 'Microsoft YaHei', sans-serif; max-width: 1100px; margin: 0 auto; padding: 20px; color: #333; background: #f8f9fa; }}
  h1 {{ color: #1a1a2e; border-bottom: 3px solid #e94560; padding-bottom: 10px; }}
  h2 {{ color: #16213e; margin-top: 30px; }}
  .summary-cards {{ display: flex; gap: 15px; margin: 20px 0; flex-wrap: wrap; }}
  .card {{ background: white; border-radius: 10px; padding: 20px; flex: 1; min-width: 180px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
  .card h3 {{ margin: 0 0 8px 0; color: #666; font-size: 14px; }}
  .card .value {{ font-size: 28px; font-weight: bold; color: #1a1a2e; }}
  table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); margin: 15px 0; }}
  th {{ background: #16213e; color: white; padding: 12px; text-align: left; }}
  td {{ padding: 10px 12px; border-bottom: 1px solid #eee; }}
  tr:hover {{ background: #f0f0f0; }}
  .section {{ background: white; border-radius: 10px; padding: 25px; margin: 20px 0; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
  .badge {{ display: inline-block; padding: 2px 10px; border-radius: 12px; font-size: 12px; font-weight: 600; }}
  .badge-green {{ background: #d4edda; color: #155724; }}
  .badge-yellow {{ background: #fff3cd; color: #856404; }}
  .badge-red {{ background: #f8d7da; color: #721c24; }}
  .footer {{ text-align: center; color: #999; font-size: 12px; margin-top: 40px; padding: 20px; border-top: 1px solid #ddd; }}
  .price-bar {{ display: inline-block; height: 20px; border-radius: 4px; background: #e94560; }}
</style>
</head>
<body>
<h1>{title}</h1>
<p>生成时间: {generated_at} | 数据来源: {platform}</p>

<div class="summary-cards">
  <div class="card"><h3>商品总数</h3><div class="value">{total_products}</div></div>
  <div class="card"><h3>评论总数</h3><div class="value">{total_reviews}</div></div>
  <div class="card"><h3>平均评分</h3><div class="value">{avg_rating}</div></div>
  <div class="card"><h3>平均价格</h3><div class="value">{avg_price} ₸</div></div>
</div>

{category_sections}

{brand_section}

{review_section}

<div class="footer">
  哈萨克斯坦卫浴市场分析系统 | 由 GitHub Actions 自动生成
</div>
</body>
</html>"""


def _build_category_section(cat_name: str, analysis: dict) -> str:
    price = analysis.get("price_analysis", {})
    rating = analysis.get("rating_analysis", {})

    html = f'<div class="section">'
    html += f'<h2>{cat_name}</h2>'
    html += f'<div class="summary-cards">'
    html += f'<div class="card"><h3>商品数</h3><div class="value">{analysis.get("count", 0)}</div></div>'
    html += f'<div class="card"><h3>均价</h3><div class="value">{price.get("avg_price", 0):.0f} ₸</div></div>'
    html += f'<div class="card"><h3>中位价</h3><div class="value">{price.get("median_price", 0):.0f} ₸</div></div>'
    html += f'<div class="card"><h3>平均评分</h3><div class="value">{rating.get("avg_rating", "-")}</div></div>'

    price_range = price.get("price_segments", {})
    max_seg = max(price_range.values()) if price_range else 1
    if max_seg == 0:
        max_seg = 1

    html += '</div>'
    html += '<h3>价格带分布</h3><table><tr><th>价位段</th><th>数量</th><th>占比</th></tr>'
    for seg_name, seg_count in price_range.items():
        pct = seg_count / max(analysis["count"], 1) * 100
        bar_w = seg_count / max_seg * 100
        html += f'<tr><td>{seg_name}</td><td>{seg_count}</td><td><div class="price-bar" style="width:{bar_w}%"></div> {pct:.0f}%</td></tr>'
    html += '</table>'

    top = analysis.get("top_products", [])
    if top:
        html += '<h3>Top 5 高评分产品</h3><table><tr><th>名称</th><th>评分</th><th>评论数</th><th>价格 (₸)</th></tr>'
        for p in top:
            html += f'<tr><td>{p.get("name", "-")[:60]}</td><td>{p.get("rating", "-")}</td><td>{p.get("review_count", 0)}</td><td>{p.get("price_kzt", 0):.0f}</td></tr>'
        html += '</table>'

    html += '</div>'
    return html


def _build_brand_table(brands: list) -> str:
    if not brands:
        return ""
    html = '<div class="section"><h2>品牌分布</h2><table><tr><th>品牌</th><th>出现次数</th></tr>'
    for b in brands[:15]:
        html += f'<tr><td>{b["brand"]}</td><td>{b["count"]}</td></tr>'
    html += '</table></div>'
    return html


def _build_review_section(products: list) -> str:
    all_reviews = []
    for p in products[:50]:
        pid = p.get("product_id", "")
        all_reviews.extend(list(load_reviews("kaspi", pid)))

    if not all_reviews:
        return ""

    from src.analysis.sentiment import summarize_sentiments
    summary = summarize_sentiments(all_reviews)

    html = '<div class="section"><h2>评论洞察</h2>'

    sd = summary.get("sentiment_distribution", {})
    html += '<div class="summary-cards">'
    html += f'<div class="card"><h3>总评论</h3><div class="value">{summary.get("total_reviews", 0)}</div></div>'
    html += f'<div class="card"><h3>正面率</h3><div class="value">{sd.get("正面率", 0)}%</div></div>'
    html += f'<div class="card"><h3>正面</h3><div class="value">{sd.get("正面", 0)}</div></div>'
    html += f'<div class="card"><h3>负面</h3><div class="value">{sd.get("负面", 0)}</div></div>'
    html += '</div>'

    keywords = summary.get("top_keywords", [])
    if keywords:
        html += '<h3>高频关键词</h3><table><tr><th>关键词</th><th>提及次数</th></tr>'
        for kw in keywords:
            html += f'<tr><td>{kw["word"]}</td><td>{kw["count"]}</td></tr>'
        html += '</table>'

    complaints = summary.get("top_complaints", [])
    if complaints:
        html += '<h3>主要投诉问题</h3><table><tr><th>问题类型</th><th>提及次数</th></tr>'
        for c in complaints:
            html += f'<tr><td>{c["issue"]}</td><td>{c["count"]}</td></tr>'
        html += '</table>'

    html += '</div>'
    return html


def generate_report(platform: str = "kaspi") -> str:
    analysis = generate_full_analysis(platform)
    if not analysis:
        logger.warning("No data to generate report")
        return ""

    products = list(load_products(platform))
    prices = analysis.get("overall_prices", {})

    category_sections = ""
    for cat, cat_analysis in analysis.get("category_summary", {}).items():
        category_sections += _build_category_section(cat, cat_analysis)

    brand_section = _build_brand_table(analysis.get("brands", []))
    review_section = _build_review_section(products)

    html = REPORT_TEMPLATE.format(
        title="哈萨克斯坦卫浴市场分析报告",
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        platform=platform.upper(),
        total_products=analysis.get("total_products", 0),
        total_reviews=analysis.get("total_reviews", 0),
        avg_rating=analysis.get("overall_ratings", {}).get("avg_rating", "-"),
        avg_price=f'{prices.get("avg_price", 0):.0f}',
        category_sections=category_sections,
        brand_section=brand_section,
        review_section=review_section,
    )

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = OUTPUT_DIR / "reports" / f"market_report_{ts}.html"
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html)

    latest_path = OUTPUT_DIR / "reports" / "latest.html"
    with open(latest_path, "w", encoding="utf-8") as f:
        f.write(html)

    logger.info(f"Report saved: {report_path}")
    logger.info(f"Latest link: {latest_path}")
    return str(report_path)
