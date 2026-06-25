import json
import urllib.request
import re
import os
from collections import defaultdict

ITEMS_URL = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/zh_cn/v1/items.json"
DD_ITEMS_URL = "https://ddragon.leagueoflegends.com/cdn/16.13.1/data/zh_CN/item.json"
OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "海克斯大乱斗装备数据.md")

CATEGORY_CN = {
    "Health": "生命值", "HealthRegen": "生命回复", "Armor": "护甲",
    "SpellBlock": "魔法抗性", "MagicResist": "魔法抗性",
    "Damage": "攻击力", "AttackSpeed": "攻击速度", "CriticalStrike": "暴击",
    "LifeSteal": "生命偷取", "SpellVamp": "全能吸血",
    "SpellDamage": "法术强度", "Mana": "法力值", "ManaRegen": "法力回复",
    "CooldownReduction": "冷却缩减", "AbilityHaste": "技能急速",
    "ArmorPenetration": "护甲穿透", "MagicPenetration": "法术穿透",
    "NonbootsMovement": "移动速度", "Boots": "鞋子",
    "OnHit": "攻击特效", "Tenacity": "韧性",
    "Active": "主动效果", "Aura": "光环", "Slow": "减速",
    "Stealth": "潜行", "Vision": "视野",
    "Consumable": "消耗品", "Trinket": "饰品", "GoldPer": "金币获取",
    "Lane": "对线装", "Jungle": "打野装", "Bilgewater": "比尔吉沃特",
}

EXCLUDED_IDS = {
    1083, 550001, 550002, 550003, 550004, 550005, 550006, 550007, 550008,
    1041, 1042, 1043,
    3301, 3302, 3303,
}

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def clean_desc(html):
    text = re.sub(r'<(mainText|stats|passive|active|rules|li|subtitleLeft)\b[^>]*>', '', html)
    text = re.sub(r'</(mainText|stats|passive|active|rules|li|subtitleLeft)>', '', text)
    text = re.sub(r'<attention>([^<]*)</attention>', r'**\1**', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = text.replace('&nbsp;', ' ').replace('&lt;', '<').replace('&gt;', '>')
    text = re.sub(r'\n+', ' ', text)
    text = re.sub(r' +', ' ', text)
    return text.strip()


def is_valid(item):
    if item["id"] in EXCLUDED_IDS:
        return False
    if item.get("requiredChampion"):
        return False
    if not item.get("inStore", False):
        return False
    if item.get("priceTotal", 0) == 0:
        return False
    desc = item.get("description", "")
    if "GeneratedTip" in desc:
        return False
    name = item.get("name", "")
    if "占位" in name or "色块" in name:
        return False
    return True


def main():
    print("正在获取装备数据...", flush=True)
    cd_items = fetch_json(ITEMS_URL)
    dd_data = fetch_json(DD_ITEMS_URL)
    dd_items = dd_data["data"]

    # Step 1: basic filtering
    valid = [i for i in cd_items if is_valid(i)]

    # Step 2: deduplicate by name (keep ARAM version for guardian items)
    name_map = {}
    for item in valid:
        name = item["name"]
        pid = item["id"]
        price = item["priceTotal"]
        if name in name_map:
            existing = name_map[name]
            existing_price = existing["priceTotal"]
            existing_id = existing["id"]
            # For guardian-type items, prefer the 22xxxx ARAM version
            is_variant_a = 220000 <= pid <= 230000
            is_variant_b = 220000 <= existing_id <= 230000
            if is_variant_a and not is_variant_b:
                name_map[name] = item
            elif not is_variant_a and is_variant_b:
                pass  # keep existing ARAM version
            elif price < existing_price:
                name_map[name] = item
            elif price == existing_price and pid < existing_id:
                name_map[name] = item
        else:
            name_map[name] = item

    items = list(name_map.values())
    item_map = {i["id"]: i for i in cd_items}

    # Step 3: exclude items that are clearly Ornn upgrades (IDs like 33xxxx)
    items = [i for i in items if not (330000 <= i["id"] <= 340000)]

    print(f"共 {len(items)} 件有效装备（已过滤 + 去重）", flush=True)

    # 分组
    consumables = []
    aram_starters = []
    basic = []
    components = []
    epic = []
    legend = []
    boots = []
    trinkets = []

    for item in items:
        cats = item.get("categories", [])
        name = item["name"]
        price = item.get("priceTotal", 0)

        if "守护者" in name and "Lane" in cats and price < 1000 and not item.get("from"):
            aram_starters.append(item)
        elif "Boots" in cats:
            boots.append(item)
        elif "Trinket" in cats:
            trinkets.append(item)
        elif "Consumable" in cats:
            consumables.append(item)
        elif "Lane" in cats and price < 600 and not item.get("from"):
            basic.append(item)
        elif price >= 2000:
            legend.append(item)
        elif price >= 1000:
            epic.append(item)
        elif item.get("from"):
            components.append(item)
        else:
            basic.append(item)

    for lst in [consumables, aram_starters, basic, components, epic, legend, boots, trinkets]:
        lst.sort(key=lambda x: (x.get("priceTotal", 0), x["name"]))

    # 生成 Markdown
    md = []
    md.append("# 英雄联盟海克斯大乱斗装备数据\n")
    md.append("> 数据版本：国服 26.13 / Data Dragon 16.13.1")
    md.append("> 数据来源：Community Dragon + Data Dragon API")
    md.append(f"> 装备总数：{len(items)} 件（已去重并过滤占位/下架/英雄专属装备）\n")
    md.append("---\n")

    sections = [
        ("消耗品与饮品", consumables),
        ("ARAM守护者装备", aram_starters),
        ("基础装备 / 对线装", basic),
        ("中级组件", components),
        ("史诗装备", epic),
        ("传说装备", legend),
        ("鞋子", boots),
        ("饰品", trinkets),
    ]

    md.append("## 目录\n")
    for sec_name, sec_items in sections:
        if sec_items:
            md.append(f"- [{sec_name}](#{sec_name.replace(' ', '-').replace('/', '-')})（{len(sec_items)} 件）")
    md.append("")

    for sec_name, sec_items in sections:
        if not sec_items:
            continue
        md.append(f"---\n")
        md.append(f"## {sec_name}\n")
        md.append(f"共 {len(sec_items)} 件\n")

        for item in sec_items:
            item_id = item["id"]
            name = item["name"]
            price = item["priceTotal"]
            price_base = item.get("price", price)
            cats = item.get("categories", [])

            dd_item = dd_items.get(str(item_id), {})
            desc_html = dd_item.get("description", "") or item.get("description", "")
            desc_clean = clean_desc(desc_html)
            plaintext = dd_item.get("plaintext", "")

            # 截取描述
            if len(desc_clean) > 200:
                desc_clean = desc_clean[:200] + "..."

            from_ids = item.get("from", [])
            to_ids = item.get("to", [])

            from_names = []
            for fid in from_ids:
                fi = item_map.get(fid, {})
                fn = fi.get("name", "")
                if fn and fn not in from_names:
                    from_names.append(fn)

            to_names = []
            for tid in to_ids[:6]:
                ti = item_map.get(tid, {})
                tn = ti.get("name", "")
                if tn and tn not in to_names:
                    to_names.append(tn)

            cat_labels = []
            for c in cats:
                cn = CATEGORY_CN.get(c, c)
                if cn not in cat_labels:
                    cat_labels.append(cn)

            md.append(f"### {name}")
            if price_base != price:
                md.append(f"- **价格**：{price} 金币（合成费 {price_base}）")
            else:
                md.append(f"- **价格**：{price} 金币")
            if from_names:
                md.append(f"- **合成配方**：{' + '.join(from_names)}")
            if to_names:
                md.append(f"- **可合成**：{'、'.join(to_names)}")
            if cat_labels:
                md.append(f"- **属性**：{'、'.join(cat_labels[:8])}")
            if plaintext and plaintext != name:
                plaintext_clean = clean_desc(plaintext)
                if plaintext_clean:
                    md.append(f"- **简介**：{plaintext_clean}")
            if desc_clean:
                md.append(f"- **详情**：{desc_clean}")
            md.append("")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(md))

    for sec_name, sec_items in sections:
        print(f"  {sec_name}: {len(sec_items)}", flush=True)
    print(f"\n文件: {OUTPUT_FILE}", flush=True)
    print(f"大小: {os.path.getsize(OUTPUT_FILE) / 1024:.1f} KB", flush=True)


if __name__ == "__main__":
    main()
