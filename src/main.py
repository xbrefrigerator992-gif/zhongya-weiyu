#!/usr/bin/env python3
"""
哈萨克斯坦卫浴市场分析系统 — 统一入口

用法:
    python main.py kaspi             爬取 Kaspi.kz 数据
    python main.py ozon              爬取 Ozon.kz 数据
    python main.py wildberries       爬取 Wildberries 数据
    python main.py all               爬取所有平台
    python main.py report            生成分析报告（复用已有数据）
    python main.py capture           启动 iPhone 抓包辅助模式
    python main.py export            导出 CSV 汇总
"""
import asyncio
import logging
import sys
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("main")


def print_banner():
    print("=" * 55)
    print("  哈萨克斯坦卫浴市场分析系统 v1.0")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 55)


async def run_kaspi():
    from src.sources.kaspi_web import KaspiWebScraper
    from src.config import SEARCH_KEYWORDS

    ENG_CATEGORY_ZH = {
        "mirror_cabinet": "镜柜",
        "washbasin": "洗手盆",
        "faucet": "水龙头",
        "cabinet": "浴室柜",
        "bathroom_set": "浴室套装",
    }

    scraper = KaspiWebScraper()
    all_products = []

    for eng_key, keywords in SEARCH_KEYWORDS.items():
        cat_cn = ENG_CATEGORY_ZH.get(eng_key, eng_key)
        kw = keywords[0]
        logger.info(f"--- 采集品类: {cat_cn} ({kw}) ---")
        products = await scraper.search_products(kw, cat_cn, max_pages=2)
        all_products.extend(products)
        logger.info(f"  → 获取 {len(products)} 件商品")

    logger.info(f"Kaspi 采集完成，共 {len(all_products)} 件商品总量")
    await scraper.close()


async def run_ozon():
    from src.sources.ozon import OzonScraper
    from src.config import PLATFORMS, SEARCH_KEYWORDS

    cfg = PLATFORMS["ozon"]
    scraper = OzonScraper(**cfg)
    logger.info("Ozon 采集开始...")
    await scraper.close()
    logger.info("Ozon 采集完成")


async def run_wildberries():
    from src.sources.wildberries import WildberriesScraper
    from src.config import SEARCH_KEYWORDS

    WB_CATEGORY_ZH = {
        "mirror_cabinet": "镜柜",
        "washbasin": "洗手盆",
        "faucet": "水龙头",
        "cabinet": "浴室柜",
        "bathroom_set": "浴室套装",
    }

    scraper = WildberriesScraper()
    all_products = []

    for eng_key, keywords in SEARCH_KEYWORDS.items():
        cat_cn = WB_CATEGORY_ZH.get(eng_key, eng_key)
        kw = keywords[0]
        logger.info(f"--- 采集品类: {cat_cn} ({kw}) ---")
        products = await scraper.search_products(kw, cat_cn, max_pages=1)
        all_products.extend(products)
        logger.info(f"  → 获取 {len(products)} 件商品")

    logger.info(f"Wildberries 采集完成，共 {len(all_products)} 件商品总量")
    await scraper.close()


def run_report():
    from src.analysis.report_generator import generate_report
    for platform in ["kaspi", "wildberries"]:
        logger.info(f"生成 {platform} 分析报告...")
        report_path = generate_report(platform)
        if report_path:
            logger.info(f"  → {report_path}")
    logger.info("报告生成完成")


def run_export():
    from src.core.data_pipeline import export_all_to_csv
    logger.info("导出 CSV...")
    export_all_to_csv()


def run_capture():
    print()
    print("  iPhone 抓包辅助模式")
    print("-" * 40)
    print("  1. 确保 Mac 和 iPhone 在同一 Wi-Fi")
    print("  2. 在终端新窗口运行: mitmproxy --mode transparent")
    print("  3. iPhone 设置 → 无线局域网 → HTTP 代理 → 手动")
    print(f"     服务器: (你的 Mac IP)  端口: 8080")
    print("  4. 在 iPhone 上打开 Kaspi App 并正常使用")
    print("  5. 访问 http://mitm.it 安装证书")
    print("  6. 浏览卫浴产品，mitmproxy 会自动捕获 API")
    print()
    print("  捕获的数据会保存在 data/capture/ 目录下")
    print()


async def run_all():
    await run_kaspi()
    await run_ozon()
    await run_wildberries()
    run_export()
    run_report()


if __name__ == "__main__":
    print_banner()

    commands = {
        "kaspi": lambda: asyncio.run(run_kaspi()),
        "ozon": lambda: asyncio.run(run_ozon()),
        "wildberries": lambda: asyncio.run(run_wildberries()),
        "all": lambda: asyncio.run(run_all()),
        "report": run_report,
        "export": run_export,
        "capture": run_capture,
    }

    if len(sys.argv) < 2:
        print("用法: python main.py <命令>")
        print(f"命令: {', '.join(commands.keys())}")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd not in commands:
        print(f"未知命令: {cmd}")
        print(f"可用命令: {', '.join(commands.keys())}")
        sys.exit(1)

    commands[cmd]()
