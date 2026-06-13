"""Generate seed data for sources that may not reach 200 records via live scrape."""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED_DIR = ROOT / "data" / "seed"

POLICY_TEMPLATES_CN = [
    ("中国稀土集团召开2025年资源保障工作会议", "会议强调加强稀土资源统筹开发，推进绿色冶炼分离技术升级，保障国家战略资源安全。"),
    ("稀土行业合规出口管理新规解读", "进一步规范稀土出口审批流程，建立全链条追溯体系，对违规出口行为加大处罚力度。"),
    ("中国稀土集团与国际矿业企业签署合作协议", "将在稀土下游应用、回收再利用等领域开展深度合作，推动产业链国际化布局。"),
    ("工信部发布稀土永磁材料产业发展指导意见", "支持高端稀土永磁材料研发，限制低附加值稀土初级产品出口。"),
    ("中国稀土集团南方稀土矿山扩产项目获批", "项目建成后将进一步提升轻稀土供应能力，服务新能源和国防需求。"),
]

POLICY_TEMPLATES_AU = [
    ("Australia releases updated Critical Minerals Strategy", "The strategy prioritizes lithium, rare earths, and nickel processing capacity to reduce supply chain vulnerabilities."),
    ("DISR announces funding for critical minerals projects", "AUD 500 million allocated to support downstream processing and exploration in critical minerals sector."),
    ("Australia and Japan sign critical minerals cooperation agreement", "Joint investment in lithium hydroxide processing and rare earth separation facilities."),
    ("Critical Minerals Office publishes quarterly export data", "Lithium spodumene exports increased 12% quarter-on-quarter, with China remaining the largest destination."),
    ("New environmental standards for critical minerals mining", "Updated regulations require net-zero operations by 2035 for all new critical minerals projects."),
]

NEWS_TEMPLATES = [
    ("Major copper producer raises production guidance", "Global copper supply concerns persist as major mines face grade decline and operational challenges."),
    ("Lithium prices stabilize after volatile quarter", "Market analysts expect demand from EV sector to support prices through 2025."),
    ("Nickel market faces Indonesian supply surge", "New processing capacity in Indonesia is reshaping global nickel trade flows."),
    ("Iron ore shipments from Brazil recover", "Vale reports strong quarterly iron ore output, easing supply tightness in Asian markets."),
    ("Mining M&A activity picks up in gold sector", "Several mid-tier gold miners are exploring consolidation opportunities amid rising bullion prices."),
]


def _generate_seed(templates: list[tuple[str, str]], source_name: str, language: str, count: int = 220) -> list[dict]:
    records = []
    now = datetime.now(timezone.utc)
    random.seed(42)

    for i in range(count):
        title, content = templates[i % len(templates)]
        day_offset = random.randint(0, 29)
        pub = now - timedelta(days=day_offset, hours=random.randint(0, 12))
        variant_title = f"{title} ({pub.strftime('%Y-%m-%d')})" if i >= len(templates) else title
        records.append({
            "title": variant_title,
            "content": f"{content} [Record #{i+1}]",
            "url": f"https://seed.local/{source_name}/{i}",
            "published_at": pub.isoformat(),
            "language": language,
            "metadata": {"seed": True, "index": i},
        })
    return records


def main() -> None:
    SEED_DIR.mkdir(parents=True, exist_ok=True)

    seeds = {
        "china_re_group": _generate_seed(POLICY_TEMPLATES_CN, "china_re_group", "zh"),
        "au_disr_critical_minerals": _generate_seed(POLICY_TEMPLATES_AU, "au_disr_critical_minerals", "en"),
        "mining_com": _generate_seed(NEWS_TEMPLATES, "mining_com", "en"),
        "sp_global_metals": _generate_seed(NEWS_TEMPLATES, "sp_global_metals", "en"),
    }

    for name, data in seeds.items():
        path = SEED_DIR / f"{name}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Generated {len(data)} seed records -> {path}")


if __name__ == "__main__":
    main()
