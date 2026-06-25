import json
import urllib.request
import time
import sys
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import re

VERSION = "16.13.1"
CHAMPION_LIST_URL = f"https://ddragon.leagueoflegends.com/cdn/{VERSION}/data/zh_CN/champion.json"
CHAMPION_DETAIL_URL = f"https://ddragon.leagueoflegends.com/cdn/{VERSION}/data/zh_CN/champion/{{}}.json"
OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "英雄技能数据.md")

ROLE_MAP = {
    "Assassin": "刺客", "Fighter": "战士", "Mage": "法师",
    "Marksman": "射手", "Support": "辅助", "Tank": "坦克",
}

STAT_LABELS = {
    "hp": "生命值", "hpperlevel": "生命值成长", "mp": "法力值",
    "mpperlevel": "法力值成长", "movespeed": "移动速度", "armor": "护甲",
    "armorperlevel": "护甲成长", "spellblock": "魔法抗性",
    "spellblockperlevel": "魔法抗性成长", "attackrange": "攻击距离",
    "hpregen": "生命回复", "hpregenperlevel": "生命回复成长",
    "mpregen": "法力回复", "mpregenperlevel": "法力回复成长",
    "crit": "暴击几率", "critperlevel": "暴击几率成长",
    "attackdamage": "攻击力", "attackdamageperlevel": "攻击力成长",
    "attackspeed": "攻击速度", "attackspeedperlevel": "攻击速度成长",
}


def fetch_json(url, retries=3):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            if i < retries - 1:
                time.sleep(0.5)
            else:
                raise e


def clean_description(text):
    text = re.sub(r'\{\{[^}]+\}\}', '', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\s+', '', text)
    return text


def format_cost(cost, cost_type, partype):
    """格式化技能消耗，cost_type 为 resource 字段，partype 为英雄的资源类型"""
    if not cost or all(c == 0 for c in cost):
        return ""
    # 使用 partype 作为资源类型显示
    if "法力" in partype:
        unit = "法力"
    elif "能量" in partype:
        unit = "能量"
    elif "怒气" in partype:
        unit = "怒气"
    elif "生命" in partype:
        unit = "生命值"
    elif "无消耗" in partype or partype == "无":
        return "无消耗"
    else:
        unit = partype if partype else ""
    return f"{'/'.join(str(c) for c in cost)}{unit}"


def format_cooldown(cd):
    return "/".join(str(c) for c in cd) + "秒"


def format_range(ranges):
    unique = list(dict.fromkeys(ranges))
    if len(unique) == 1:
        return str(unique[0])
    return "/".join(str(r) for r in ranges)


def fetch_single_champion(c):
    """获取单个英雄的详细数据，返回 (champ_info, md_text)"""
    champ_id = c["id"]
    try:
        detail = fetch_json(CHAMPION_DETAIL_URL.format(champ_id))
        data = detail["data"][champ_id]
    except Exception as e:
        return c, f"### {c['name']} · {champ_id}\n> 数据获取失败\n"

    roles_cn = [ROLE_MAP.get(r, r) for r in data.get("tags", [])]
    roles_str = " / ".join(roles_cn)
    resource_type = data.get("partype", "")

    lines = [f"### {c['name']} · {data['title']}（{roles_str}）\n"]

    # 基础属性
    stats = data.get("stats", {})
    stat_parts = []
    if stats.get("hp"):
        stat_parts.append(f"生命值 {stats['hp']}(+{stats.get('hpperlevel',0)}/级)")
    if stats.get("mp"):
        stat_parts.append(f"{resource_type} {stats['mp']}(+{stats.get('mpperlevel',0)}/级)")
    if stats.get("movespeed"):
        stat_parts.append(f"移速 {stats['movespeed']}")
    if stats.get("attackrange"):
        stat_parts.append(f"射程 {stats['attackrange']}")
    if stats.get("armor"):
        stat_parts.append(f"护甲 {stats['armor']}(+{stats.get('armorperlevel',0)}/级)")
    if stats.get("spellblock"):
        stat_parts.append(f"魔抗 {stats['spellblock']}(+{stats.get('spellblockperlevel',0)}/级)")
    if stats.get("attackdamage"):
        stat_parts.append(f"攻击力 {stats['attackdamage']}(+{stats.get('attackdamageperlevel',0)}/级)")
    if stats.get("attackspeed"):
        stat_parts.append(f"攻速 {stats['attackspeed']}(+{stats.get('attackspeedperlevel',0)}%/级)")
    lines.append(f"**基础属性**：{' · '.join(stat_parts)}\n")

    # 被动技能
    passive = data.get("passive", {})
    if passive:
        pname = passive.get("name", "")
        pdesc = clean_description(passive.get("description", ""))
        lines.append(f"- **被动 - {pname}**：{pdesc}\n")

    # 主动技能
    spells = data.get("spells", [])
    spell_slots = ["Q", "W", "E", "R"]
    for i, spell in enumerate(spells):
        slot = spell_slots[i] if i < len(spell_slots) else f"技能{i+1}"
        spell_name = spell.get("name", "")
        spell_desc = clean_description(spell.get("description", ""))
        cooldown = spell.get("cooldown", [])
        cost = spell.get("cost", [])
        cost_type = spell.get("resource", "")
        range_data = spell.get("range", [])

        parts = [f"冷却 {format_cooldown(cooldown)}"]
        cost_str = format_cost(cost, cost_type, resource_type)
        if cost_str:
            parts.append(f"消耗 {cost_str}")
        if range_data and range_data[0] > 0:
            parts.append(f"射程 {format_range(range_data)}")

        lines.append(f"- **{slot} - {spell_name}**：{spell_desc}")
        lines.append(f"  `{' | '.join(parts)}`\n")

    return c, "\n".join(lines)


def main():
    print("正在获取英雄列表...", flush=True)
    champion_list = fetch_json(CHAMPION_LIST_URL)
    champions = champion_list["data"]
    total = len(champions)
    print(f"共 {total} 个英雄", flush=True)

    # 构建英雄列表
    all_champs = []
    for key, champ in champions.items():
        roles_cn = [ROLE_MAP.get(r, r) for r in champ["tags"]]
        all_champs.append({
            "key": champ["key"],
            "name": champ["name"],
            "id": key,
            "roles": roles_cn,
            "difficulty": champ["info"]["difficulty"],
        })
    all_champs.sort(key=lambda c: int(c["key"]))

    # 并行获取技能数据
    print(f"正在并行获取 {total} 个英雄的技能数据（10线程）...", flush=True)
    results = {}
    completed = 0
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(fetch_single_champion, c): c for c in all_champs}
        for future in as_completed(futures):
            c, md_text = future.result()
            results[int(c["key"])] = md_text
            completed += 1
            if completed % 20 == 0 or completed == total:
                print(f"  进度: {completed}/{total}", flush=True)

    # 生成 Markdown
    print("正在生成 Markdown...", flush=True)
    md_lines = []
    md_lines.append("# 英雄联盟全英雄技能数据\n")
    md_lines.append(f"> 数据版本：{VERSION}（国服 26.13）")
    md_lines.append(f"> 数据来源：Riot Games Data Dragon API")
    md_lines.append(f"> 英雄总数：{total}\n")
    md_lines.append("---\n")

    # 概览表
    md_lines.append("## 英雄概览\n")
    md_lines.append("| # | 英雄 | 英文名 | 定位 | 难度 |")
    md_lines.append("| --- | --- | --- | --- | --- |")
    for c in all_champs:
        roles_str = "、".join(c["roles"])
        md_lines.append(f"| {c['key']} | {c['name']} | {c['id']} | {roles_str} | {c['difficulty']}/10 |")
    md_lines.append("")
    md_lines.append("---\n")
    md_lines.append("## 英雄技能详情\n")

    # 按 key 排序输出
    for c in all_champs:
        key = int(c["key"])
        if key in results:
            md_lines.append(results[key])
            md_lines.append("")
        else:
            md_lines.append(f"### {c['name']} · {c['id']}")
            md_lines.append("> 数据获取失败\n")

    # 写入文件
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    print(f"完成！文件已保存至: {OUTPUT_FILE}", flush=True)
    print(f"文件大小: {os.path.getsize(OUTPUT_FILE) / 1024:.1f} KB", flush=True)


if __name__ == "__main__":
    main()
