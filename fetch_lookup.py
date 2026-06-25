import json
import urllib.request
import re
import os

CD_BASE = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/zh_cn/v1/"
OUTPUT_AUG = os.path.join(os.path.dirname(__file__), "英雄海克斯适配检索表.md")
OUTPUT_ITEM = os.path.join(os.path.dirname(__file__), "英雄装备适配检索表.md")

ROLE_CN = {"assassin": "刺客", "fighter": "战士", "mage": "法师",
           "marksman": "射手", "support": "辅助", "tank": "坦克"}

ROLE_ITEM_MAP = {
    "marksman": ["Damage", "AttackSpeed", "CriticalStrike", "LifeSteal", "ArmorPenetration", "OnHit"],
    "mage": ["SpellDamage", "Mana", "ManaRegen", "AbilityHaste", "MagicPenetration", "CooldownReduction"],
    "assassin": ["Damage", "ArmorPenetration", "AbilityHaste", "OnHit", "NonbootsMovement"],
    "tank": ["Health", "Armor", "SpellBlock", "HealthRegen", "Tenacity", "Active"],
    "fighter": ["Health", "Damage", "AbilityHaste", "LifeSteal", "OnHit", "Tenacity"],
    "support": ["Health", "AbilityHaste", "ManaRegen", "SpellBlock", "Active"],
}

EXCLUDED_IDS = {1083, 550001, 550002, 550003, 550004, 550005, 550006, 550007, 550008}
EXCLUDED_NAMES = {"已弃用的装备", "占位", "色块", "派对礼品", "帽子饮品", "空"}

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

def clean_desc(html):
    text = re.sub(r'<(mainText|stats|passive|active|rules|li|subtitleLeft|rarityLegendary)\b[^>]*>', '', html)
    text = re.sub(r'</(mainText|stats|passive|active|rules|li|subtitleLeft|rarityLegendary)>', '', text)
    text = re.sub(r'<attention>([^<]*)</attention>', r'**\1**', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = text.replace('&nbsp;', ' ').replace('&lt;', '<').replace('&gt;', '>')
    text = re.sub(r'\n+', ' ', text).strip()
    text = re.sub(r' +', ' ', text)
    return text

def is_valid_item(item):
    if item["id"] in EXCLUDED_IDS: return False
    if item.get("requiredChampion"): return False
    if not item.get("inStore", False): return False
    if item.get("priceTotal", 0) == 0: return False
    name = item.get("name", "")
    for bad in EXCLUDED_NAMES:
        if bad in name: return False
    if "GeneratedTip" in item.get("description", ""): return False
    if item.get("specialRecipe", 0) != 0: return False
    # 过滤类别过多的特殊物品（金铲铲、飞升护符、属性加成等）
    if len(item.get("categories", [])) > 10: return False
    return True

def main():
    print("正在加载数据...", flush=True)

    # 加载英雄
    champs_summary = [c for c in fetch_json(CD_BASE + "champion-summary.json") if c["id"] > 0]
    champion_details = {}
    for ch in champs_summary:
        try:
            champion_details[ch["id"]] = fetch_json(CD_BASE + f"champions/{ch['id']}.json")
        except:
            pass
    print(f"英雄: {len(champion_details)}", flush=True)

    # 加载装备
    cd_items = fetch_json(CD_BASE + "items.json")
    items_raw = [i for i in cd_items if is_valid_item(i)]
    name_map = {}
    for item in items_raw:
        name = item["name"]
        pid = item["id"]
        if name in name_map:
            existing = name_map[name]
            is_aram = 220000 <= pid <= 230000
            is_aram_existing = 220000 <= existing["id"] <= 230000
            if is_aram and not is_aram_existing:
                name_map[name] = item
            elif item["priceTotal"] < existing["priceTotal"]:
                name_map[name] = item
        else:
            name_map[name] = item
    items = list(name_map.values())
    print(f"装备: {len(items)}", flush=True)

    # 加载符文
    cherry_raw = fetch_json(CD_BASE + "cherry-augments.json")
    aug_name_map = {}
    for a in cherry_raw:
        name = a.get("nameTRA", "")
        if "已移除" in name: continue
        if name not in aug_name_map:
            aug_name_map[name] = a
    augments = list(aug_name_map.values())
    print(f"符文: {len(augments)}", flush=True)

    rarity_label = {"kPrismatic": "🔴 棱彩", "kGold": "🟠 黄金", "kSilver": "🟡 白银"}

    # ===== 英雄-装备检索表 =====
    print("生成英雄-装备检索表...", flush=True)
    md_i = []
    md_i.append("# 英雄联盟海克斯大乱斗 — 英雄装备适配检索表\n")
    md_i.append("> 数据版本：国服 26.13 | 基于英雄角色定位 × 装备属性自动匹配")
    md_i.append(f"> 覆盖英雄：{len(champion_details)} | 在售装备：{len(items)}\n")
    md_i.append("---\n## 检索说明\n")
    md_i.append("- 推荐基于：**主要角色**（高权重）+ **伤害类型** + **攻击类型** 与装备属性交集得分")
    md_i.append("- ★★★ 核心推荐 | ★★ 优质选择")
    md_i.append("- 实际出装需根据对局情况灵活调整\n")
    md_i.append("---\n## 英雄装备适配表\n")

    for ch_id in sorted(champion_details.keys()):
        d = champion_details[ch_id]
        name = d["name"]
        title = d.get("title", "")
        roles = d.get("roles", [])
        roles_cn = "、".join(ROLE_CN.get(r.lower(), r) for r in roles)
        tac = d.get("tacticalInfo", {})
        dmg_type = "魔法" if tac.get("damageType") == "kMagic" else ("物理" if tac.get("damageType") == "kPhysical" else "混合")
        atk_type = "远程" if tac.get("attackType") == "ranged" else "近战"
        diff = {1: "低", 2: "中", 3: "高"}.get(tac.get("difficulty", 0), "?")

        primary_role = roles[0].lower() if roles else ""

        # 评分
        scored = []
        for item in items:
            cats = item.get("categories", [])
            score = 0
            preferred = ROLE_ITEM_MAP.get(primary_role, [])
            for cat in cats:
                if cat in preferred:
                    score += 4
            for role in roles[1:]:
                preferred2 = ROLE_ITEM_MAP.get(role.lower(), [])
                for cat in cats:
                    if cat in preferred2:
                        score += 1
            if dmg_type == "魔法":
                if "SpellDamage" in cats: score += 4
                if "MagicPenetration" in cats: score += 3
                if "Mana" in cats or "ManaRegen" in cats: score += 2
            else:
                if "Damage" in cats: score += 4
                if "ArmorPenetration" in cats: score += 3
                if "LifeSteal" in cats or "SpellVamp" in cats: score += 2
                if "CriticalStrike" in cats and atk_type == "远程": score += 3
                if "OnHit" in cats: score += 2
            # 排除不匹配
            if dmg_type == "物理" and "SpellDamage" in cats and "Damage" not in cats and "AttackSpeed" not in cats:
                score -= 6
            if dmg_type == "魔法" and "Damage" in cats and "SpellDamage" not in cats and "AttackSpeed" not in cats:
                score -= 4
            if score >= 2:
                scored.append((score, item))
        scored.sort(key=lambda x: -x[0])

        top_score = scored[0][0] if scored else 0
        three_s = [(s, i) for s, i in scored if s >= max(8, top_score - 3) and i["priceTotal"] >= 2000][:5]
        two_s = [(s, i) for s, i in scored if s >= max(5, top_score - 6) and (s, i) not in three_s]
        two_l = [(s, i) for s, i in two_s if i["priceTotal"] >= 2000][:5]
        two_e = [(s, i) for s, i in two_s if 1000 <= i["priceTotal"] < 2000][:3]

        md_i.append(f"### {name} · {title}")
        md_i.append(f"- 定位：{roles_cn} | 伤害：{dmg_type} | {atk_type} | 难度：{diff}\n")
        if three_s:
            md_i.append("**★★★ 核心**：")
            md_i.append("、".join(f"{i['name']}（{i['priceTotal']}g）" for _, i in three_s))
            md_i.append("")
        if two_l:
            md_i.append("**★★ 优质**：")
            md_i.append("、".join(f"{i['name']}（{i['priceTotal']}g）" for _, i in two_l))
            md_i.append("")
        if two_e:
            md_i.append("**★★ 组件**：")
            md_i.append("、".join(f"{i['name']}（{i['priceTotal']}g）" for _, i in two_e))
            md_i.append("")
        md_i.append("")

    with open(OUTPUT_ITEM, "w", encoding="utf-8") as f:
        f.write("\n".join(md_i))
    print(f"  装备表: {os.path.getsize(OUTPUT_ITEM)/1024:.1f}KB", flush=True)

    # ===== 英雄-海克斯检索表 =====
    print("生成英雄-海克斯检索表...", flush=True)
    md_a = []
    md_a.append("# 英雄联盟海克斯大乱斗 — 英雄海克斯强化符文适配检索表\n")
    md_a.append("> 数据版本：国服 26.13 | 基于英雄角色定位 × 玩法特征自动匹配")
    md_a.append(f"> 覆盖英雄：{len(champion_details)} | 有效符文：{len(augments)}\n")
    md_a.append("---\n## 检索说明\n")
    md_a.append("- 阶位：🔴 棱彩 | 🟠 黄金 | 🟡 白银")
    md_a.append("- ★★★ 核心推荐 | ★★ 优质选择 | ★ 可选")
    md_a.append("- 基于**角色定位**、**伤害类型**、**玩法特征**（伤害/耐久/控制/机动/辅助）匹配\n")
    md_a.append("---\n## 英雄符文适配表\n")

    for ch_id in sorted(champion_details.keys()):
        d = champion_details[ch_id]
        name = d["name"]
        title = d.get("title", "")
        roles = d.get("roles", [])
        roles_cn = "、".join(ROLE_CN.get(r.lower(), r) for r in roles)
        play = d.get("playstyleInfo", {})
        tac = d.get("tacticalInfo", {})
        dmg = play.get("damage", 0)
        dur = play.get("durability", 0)
        cc = play.get("crowdControl", 0)
        mob = play.get("mobility", 0)
        util = play.get("utility", 0)
        dmg_type = "魔法" if tac.get("damageType") == "kMagic" else ("物理" if tac.get("damageType") == "kPhysical" else "混合")
        atk_type = "远程" if tac.get("attackType") == "ranged" else "近战"

        md_a.append(f"### {name} · {title}")
        md_a.append(f"- 定位：{roles_cn} | 伤害：{dmg_type} | {atk_type}")
        feats = []
        if dmg >= 3: feats.append("高伤害")
        if dur >= 3: feats.append("高耐久")
        if cc >= 3: feats.append("强控制")
        if mob >= 3: feats.append("高机动")
        if util >= 3: feats.append("强辅助")
        if feats: md_a.append(f"- 特征：{'、'.join(feats)}")
        md_a.append("")

        primary_role = roles[0].lower() if roles else ""
        all_roles = [r.lower() for r in roles]
        is_marksman = "marksman" in all_roles
        is_assassin = "assassin" in all_roles
        is_tank = "tank" in all_roles
        is_support = "support" in all_roles
        is_mage = "mage" in all_roles
        is_fighter = "fighter" in all_roles

        # 通用排除符文（太泛用或转换类）
        EXCLUDED_AUG = {"物理转魔法", "魔法转物理", "属性！", "属性叠属性！", "属性叠属性叠属性！"}

        for rarity in ["kPrismatic", "kGold", "kSilver"]:
            rarity_augs = [a for a in augments if a.get("rarity") == rarity]
            scored_augs = []
            for aug in rarity_augs:
                aname = aug.get("nameTRA", "")
                aid = aug.get("augmentNameId", "").lower()
                if aname in EXCLUDED_AUG:
                    continue
                score = 0

                # === 伤害类型匹配 ===
                if dmg_type == "魔法":
                    if any(k in aname for k in ["法术", "魔法", "法强", "灼烧", "彗星", "珠光", "超凡邪恶"]): score += 3
                    if any(k in aid for k in ["ap", "mage", "magic", "spell"]): score += 2
                if dmg_type == "物理":
                    if any(k in aname for k in ["攻击力", "穿甲", "物理"]): score += 3
                    if any(k in aid for k in ["ad", "attack", "physical"]): score += 2

                # === 角色专属匹配 ===
                if is_marksman:
                    if any(k in aname for k in ["暴击", "攻击速度", "瞄准镜", "射程", "飞弹", "双刀", "连拨", "台风"]): score += 4
                    if any(k in aname for k in ["双发快射", "灵魂虹吸", "易损", "无尽之刃", "关键暴击"]): score += 3
                elif is_assassin:
                    if any(k in aname for k in ["穿甲", "暗影", "移动速度", "冲刺", "闪现", "疾奔"]): score += 3
                    if any(k in aname for k in ["暗行者", "利刃华尔兹", "残忍", "飞身踢"]): score += 3
                    # 刺客不推荐暴击符文
                    if "暴击" in aname: score -= 4
                elif is_tank:
                    if any(k in aname for k in ["生命值", "护甲", "魔抗", "护盾", "体型", "歌利亚", "钢铁", "坦克引擎"]): score += 4
                    if any(k in aname for k in ["回复", "治疗", "生命偷取", "全能吸血", "复苏", "重量级"]): score += 3
                    # 坦克不推荐暴击/法术符文
                    if "暴击" in aname: score -= 4
                elif is_fighter:
                    if any(k in aname for k in ["攻击力", "生命值", "全能吸血", "护盾", "渴血", "巨人杀手", "征服者"]): score += 3
                    if any(k in aname for k in ["生命偷取", "回复", "坚韧", "豪气", "战斗"]): score += 2
                    # 战士不推荐纯暴击符文
                    if "暴击" in aname and not is_marksman: score -= 2

                if is_mage and not is_marksman:
                    if any(k in aname for k in ["法术强度", "技能急速", "法力", "冷却", "循环往复", "大法师"]): score += 3
                    if any(k in aname for k in ["珠光护手", "超凡邪恶", "炼狱导管", "魔法飞弹", "尤里卡"]): score += 3

                if is_support:
                    if any(k in aname for k in ["治疗", "护盾", "增益", "祝福", "辅助", "团队", "风语者"]): score += 4
                    if any(k in aname for k in ["黎明", "急救", "天音", "灵魄", "全心为你", "喂呜喂呜"]): score += 3

                # === 攻击类型匹配 ===
                if atk_type == "远程":
                    if any(k in aname for k in ["瞄准镜", "攻击距离", "射程"]): score += 3
                if atk_type == "近战":
                    if any(k in aname for k in ["巨人", "体型", "亮出你的剑"]): score += 2

                # === 玩法特征匹配 ===
                if dmg >= 3 and not any(k in aname for k in ["暴击"]):
                    if any(k in aname for k in ["伤害", "攻击力", "法术强度", "穿甲", "物法皆修"]): score += 2
                if dur >= 3:
                    if any(k in aname for k in ["生命值", "护甲", "魔抗", "护盾", "体型", "歌利亚"]): score += 2
                if cc >= 3:
                    if any(k in aname for k in ["定身", "控制", "眩晕", "束缚", "减速", "冰寒", "嘲讽", "扇巴掌"]): score += 2
                if mob >= 3:
                    if any(k in aname for k in ["移动速度", "冲刺", "跳跃", "闪现", "疾奔", "暗影", "全凭身法"]): score += 2
                if util >= 3:
                    if any(k in aname for k in ["治疗", "护盾", "增益", "祝福", "辅助", "团队"]): score += 2

                if score > 0:
                    scored_augs.append((score, aug))
            scored_augs.sort(key=lambda x: -x[0])

            if scored_augs:
                top3 = scored_augs[:4]
                md_a.append(f"**{rarity_label[rarity]}**：")
                md_a.append("、".join(
                    f"{aug['nameTRA']}{'★★★' if s >= 7 else ('★★' if s >= 4 else '★')}"
                    for s, aug in top3
                ))
                md_a.append("")
        md_a.append("")

    with open(OUTPUT_AUG, "w", encoding="utf-8") as f:
        f.write("\n".join(md_a))
    print(f"  符文表: {os.path.getsize(OUTPUT_AUG)/1024:.1f}KB", flush=True)
    print("完成！", flush=True)

if __name__ == "__main__":
    main()
