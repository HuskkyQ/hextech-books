#!/usr/bin/env python3
"""Generate mechanism-backed ARAM Mayhem synergy guides from local source docs."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).parent
CHAMPION_SOURCE = ROOT / "英雄技能数据.md"
AUGMENT_SOURCE = ROOT / "海克斯大乱斗强化符文详解.md"
ITEM_SOURCE = ROOT / "海克斯大乱斗装备数据.md"
HERO_OUTPUT = ROOT / "英雄与海克斯搭配指南.md"
AUGMENT_OUTPUT = ROOT / "海克斯与装备搭配指南.md"


@dataclass
class Champion:
    title: str
    name: str
    roles: list[str]
    base: str
    skills: list[tuple[str, str]]
    range: int
    tags: set[str]


@dataclass
class Augment:
    name: str
    tier: str
    description: str
    tags: set[str]
    group: str


@dataclass
class Item:
    name: str
    attributes: str
    description: str
    tags: set[str]


TAG_PATTERNS = {
    "普攻": r"普攻|普通攻击|下次攻击|每.{0,3}次攻击|攻击会|强化攻击",
    "攻击特效": r"攻击特效|命中效果|命中时|施加命中|附带",
    "攻速": r"攻击速度|攻速",
    "暴击": r"暴击",
    "攻击力": r"攻击力|物理伤害",
    "法强": r"法术强度|法强|魔法伤害",
    "技能伤害": r"技能|法术",
    "持续伤害": r"持续伤害|每秒|灼烧|中毒|流血|烧伤",
    "控制": r"晕眩|眩晕|击飞|击退|嘲讽|禁锢|定身|恐惧|魅惑|沉默|缚地|睡眠|压制",
    "减速": r"减速|移动速度降低",
    "位移": r"冲刺|突进|位移|闪烁|跳向|跃向|冲锋|传送",
    "移速": r"移动速度|移速|加速",
    "攻击距离": r"攻击距离|射程|远距离",
    "生命值": r"生命值|生命",
    "护甲": r"护甲",
    "魔抗": r"魔法抗性|魔抗",
    "法力值": r"法力|能量",
    "技能急速": r"技能急速|冷却|返还",
    "治疗": r"治疗|回复.{0,5}生命|生命偷取|全能吸血|吸血",
    "护盾": r"护盾",
    "召唤物": r"召唤物|宠物|炮台|植物|分身|士兵|雾行者|提伯斯|小菊|蜘蛛|沙兵|虚灵|盒子",
    "终极技能": r"终极技能|大招|施放R|释放R",
    "雪球": r"雪球",
    "任务": r"任务|需求：|奖励：",
    "经济": r"金币|锻造器|经济",
    "装备升级": r"升级：|装备【|持有【",
    "引导": r"引导",
    "旋转": r"旋转|转圈|旋风",
}


GROUPS = [
    "普攻、攻速与攻击特效",
    "暴击",
    "技能伤害与法强",
    "持续伤害与灼烧",
    "冷却与技能循环",
    "生命值、双抗与坦克",
    "治疗、护盾与吸血",
    "位移、移速与攻击距离",
    "法力值与属性转化",
    "控制与团队辅助",
    "召唤物、雪球和特殊机制",
    "任务、装备升级与经济",
]


EXPLICIT_GROUPS = {
    "属性！": "任务、装备升级与经济",
    "属性叠属性！": "任务、装备升级与经济",
    "属性叠属性叠属性！": "任务、装备升级与经济",
    "质变：棱彩阶": "任务、装备升级与经济",
    "质变：混沌": "任务、装备升级与经济",
    "潘朵拉的盒子": "任务、装备升级与经济",
    "掷骰狂人": "任务、装备升级与经济",
    "捐赠": "任务、装备升级与经济",
    "位面转移": "召唤物、雪球和特殊机制",
    "吵闹鬼": "召唤物、雪球和特殊机制",
    "闪闪现现": "位移、移速与攻击距离",
    "叠角龙": "任务、装备升级与经济",
}


EXPLICIT_TAGS = {
    "叠角龙": {"任务", "生命值", "技能急速"},
    "任务：钢化你心": {"任务", "装备升级", "生命值"},
    "升级：献祭": {"装备升级", "生命值", "持续伤害"},
    "升级：收集者": {"装备升级", "暴击", "经济"},
    "升级：中娅": {"装备升级", "法强", "技能急速"},
    "升级：无尽之刃": {"装备升级", "暴击"},
    "升级：耀光": {"装备升级", "普攻", "攻击特效"},
    "任务：艾卡西亚的陷落": {"任务", "装备升级", "生命值", "持续伤害"},
    "任务：沃格勒特的巫师帽": {"任务", "装备升级", "法强"},
}


ITEM_PREFERENCES = {
    "普攻": ["破败王者之刃", "三相之力", "海克斯科技枪刃"],
    "攻击特效": ["鬼索的狂暴之刃", "破败王者之刃", "纳什之牙"],
    "攻速": ["鬼索的狂暴之刃", "幻影之舞", "纳什之牙"],
    "暴击": ["无尽之刃", "收集者", "幻影之舞"],
    "攻击力": ["霸王血铠", "黑色切割者", "朔极之矛"],
    "法强": ["灭世者的死亡之帽", "卢登的回声", "影焰"],
    "技能伤害": ["卢登的回声", "视界专注", "灭世者的死亡之帽"],
    "持续伤害": ["兰德里的折磨", "黯炎火炬", "裂隙制造者"],
    "控制": ["帝国指令", "深渊面具", "冰脉护手"],
    "减速": ["帝国指令", "赛瑞尔达的怨恨", "冰脉护手"],
    "位移": ["星蚀", "三相之力", "宇宙驱动"],
    "移速": ["宇宙驱动", "幻影之舞", "舒瑞娅的战歌"],
    "攻击距离": ["疾射火炮", "视界专注", "卢登的回声"],
    "生命值": ["心之钢", "霸王血铠", "狂徒铠甲"],
    "护甲": ["荆棘之甲", "兰顿之兆", "日炎圣盾"],
    "魔抗": ["振奋盔甲", "自然之力", "璀璨回响"],
    "法力值": ["魔宗", "时光之杖", "大天使之杖"],
    "技能急速": ["朔极之矛", "公理圆弧", "宇宙驱动"],
    "治疗": ["振奋盔甲", "裂隙制造者", "月石再生器"],
    "护盾": ["振奋盔甲", "月石再生器", "钢铁烈阳之匣"],
    "召唤物": ["兰德里的折磨", "瑞莱的冰晶节杖", "纳什之牙"],
    "终极技能": ["公理圆弧", "朔极之矛", "恶意"],
    "雪球": ["夜之锋刃", "中娅沙漏", "星蚀"],
    "经济": ["班德尔威能饮品", "班德尔急速饮品", "班德尔活力饮品"],
}


EXPLICIT_ITEMS = {
    "升级：献祭": ["日炎圣盾", "璀璨回响"],
    "升级：收集者": ["收集者"],
    "升级：中娅": ["中娅沙漏", "沃格勒特的巫师帽"],
    "任务：钢化你心": ["心之钢"],
    "升级：无尽之刃": ["无尽之刃"],
    "升级：耀光": ["三相之力", "巫妖之祸", "冰脉护手"],
    "任务：艾卡西亚的陷落": ["日炎圣盾", "璀璨回响"],
    "任务：沃格勒特的巫师帽": ["灭世者的死亡之帽", "中娅沙漏", "沃格勒特的巫师帽"],
    "叠角龙": ["心之钢", "狂妄", "时光之杖"],
    "死亡之环": ["振奋盔甲", "狂徒铠甲", "无终恨意"],
    "风语者的祝福": ["月石再生器", "流水法杖", "炽热香炉"],
    "灵魄炸弹": ["月石再生器", "救赎", "流水法杖"],
    "全心为你": ["月石再生器", "流水法杖", "炽热香炉"],
    "仆从大师": ["兰德里的折磨", "瑞莱的冰晶节杖", "纳什之牙"],
    "由心及物": ["大天使之杖", "时光之杖", "魔宗"],
    "溢流": ["大天使之杖", "时光之杖", "魔宗"],
    "注魔": ["魔宗", "大天使之杖", "时光之杖"],
    "全凭身法": ["朔极之矛", "宇宙驱动", "星蚀"],
}


DIRECT_ITEM_REQUIREMENTS = {
    "升级：献祭", "升级：收集者", "升级：中娅", "任务：钢化你心",
    "升级：无尽之刃", "升级：耀光", "任务：艾卡西亚的陷落",
    "任务：沃格勒特的巫师帽",
}


NO_REQUIRED_ITEMS = {
    "属性！", "属性叠属性！", "属性叠属性叠属性！", "质变：棱彩阶", "质变：混沌",
    "潘朵拉的盒子", "掷骰狂人", "捐赠", "吵闹鬼", "位面转移", "魄罗蛮冲",
    "转得我眩晕了", "软弹啪叽抓", "下雪天", "冰雪爆裂", "神圣雪球", "弹球",
    "史上最大雪球", "闪闪现现", "闪光弹", "过量延伸者", "尊我为王",
}


def tags_for(text: str) -> set[str]:
    return {tag for tag, pattern in TAG_PATTERNS.items() if re.search(pattern, text, re.I)}


def parse_champions() -> list[Champion]:
    text = CHAMPION_SOURCE.read_text(encoding="utf-8")
    matches = list(re.finditer(r"^### (.+?) · (.+?)（(.+?)）\s*$", text, re.M))
    champions = []
    for index, match in enumerate(matches):
        block = text[match.end(): matches[index + 1].start() if index + 1 < len(matches) else len(text)]
        base_match = re.search(r"\*\*基础属性\*\*：(.+)", block)
        base = base_match.group(1).strip() if base_match else ""
        range_match = re.search(r"射程\s+(\d+)", base)
        attack_range = int(range_match.group(1)) if range_match else 0
        skills = [
            (name.strip(), desc.strip())
            for name, desc in re.findall(r"^- \*\*(.+?)\*\*：(.+)$", block, re.M)
        ]
        roles = [role.strip() for role in match.group(3).split("/")]
        combined = " ".join(desc for _, desc in skills)
        tags = tags_for(combined)
        summon_champions = {
            "安妮", "艾翁", "约里克", "马尔扎哈", "黑默丁格", "萨科", "伊莉丝",
            "婕拉", "阿兹尔", "纳亚菲利", "贝尔维斯", "千珏",
        }
        spin_champions = {"盖伦", "德莱厄斯", "卡特琳娜", "孙悟空", "莎弥拉", "泰达米尔", "贾克斯"}
        channel_champions = {"努努和威朗普", "费德提克", "厄运小姐", "卡特琳娜", "莎弥拉", "卡尔萨斯", "维克兹", "泽拉斯"}
        if match.group(2) in summon_champions:
            tags.add("召唤物")
        if match.group(2) in spin_champions:
            tags.add("旋转")
        else:
            tags.discard("旋转")
        if match.group(2) in channel_champions:
            tags.add("引导")
        if "法师" in roles:
            tags.update({"法强", "技能伤害"})
        if "射手" in roles:
            tags.update({"普攻", "攻速", "暴击", "攻击力"})
        if "坦克" in roles:
            tags.update({"生命值", "护甲", "魔抗"})
        if "辅助" in roles:
            tags.add("团队辅助")
        if "刺客" in roles:
            tags.update({"位移", "技能伤害"})
        if "战士" in roles:
            tags.update({"攻击力", "生命值"})
        if attack_range >= 525:
            tags.add("远程")
        else:
            tags.add("近战")
        if re.search(r"法力\s+\d+", base):
            tags.add("法力值")
        champions.append(
            Champion(match.group(1), match.group(2), roles, base, skills, attack_range, tags)
        )
    assert len(champions) == 173, f"英雄解析数量异常：{len(champions)}"
    return champions


def choose_group(tags: set[str], name: str) -> str:
    if name in EXPLICIT_GROUPS:
        return EXPLICIT_GROUPS[name]
    priorities = [
        ({"任务", "经济", "装备升级"}, "任务、装备升级与经济"),
        ({"雪球", "召唤物"}, "召唤物、雪球和特殊机制"),
        ({"控制", "团队辅助"}, "控制与团队辅助"),
        ({"法力值"}, "法力值与属性转化"),
        ({"治疗", "护盾"}, "治疗、护盾与吸血"),
        ({"生命值", "护甲", "魔抗"}, "生命值、双抗与坦克"),
        ({"持续伤害"}, "持续伤害与灼烧"),
        ({"暴击"}, "暴击"),
        ({"普攻", "攻击特效", "攻速"}, "普攻、攻速与攻击特效"),
        ({"位移", "移速", "攻击距离"}, "位移、移速与攻击距离"),
        ({"技能急速", "终极技能"}, "冷却与技能循环"),
    ]
    for wanted, group in priorities:
        if tags & wanted:
            return group
    return "技能伤害与法强"


def parse_augments() -> list[Augment]:
    text = AUGMENT_SOURCE.read_text(encoding="utf-8")
    augments = []
    tier = ""
    for line in text.splitlines():
        tier_match = re.match(r"^## (白银阶|黄金阶|棱彩阶)", line)
        if tier_match:
            tier = tier_match.group(1)
            continue
        match = re.match(r"^\d+\. \*\*(.+?)\*\*：(.+)$", line)
        if not match or not tier:
            continue
        name, description = match.groups()
        description = description.replace("！。", "！").replace(".。", "。")
        tags = tags_for(f"{name} {description}")
        tags.update(EXPLICIT_TAGS.get(name, set()))
        if "友军" in description or "团队" in description:
            tags.add("团队辅助")
        augments.append(Augment(name, tier, description.strip(), tags, choose_group(tags, name)))
    assert len(augments) == 198, f"海克斯解析数量异常：{len(augments)}"
    assert len({augment.name for augment in augments}) == 198, "海克斯名称存在重复"
    return augments


def parse_items() -> dict[str, Item]:
    text = ITEM_SOURCE.read_text(encoding="utf-8")
    matches = list(re.finditer(r"^### (.+)$", text, re.M))
    items = {}
    for index, match in enumerate(matches):
        block = text[match.end(): matches[index + 1].start() if index + 1 < len(matches) else len(text)]
        attr_match = re.search(r"^- \*\*属性\*\*：(.+)$", block, re.M)
        detail_match = re.search(r"^- \*\*详情\*\*：(.+)$", block, re.M)
        attributes = attr_match.group(1).strip() if attr_match else ""
        description = detail_match.group(1).strip() if detail_match else ""
        name = match.group(1).strip()
        items[name] = Item(name, attributes, description, tags_for(f"{name} {attributes} {description}"))
    assert len(items) == 298, f"装备解析数量异常：{len(items)}"
    return items


def skill_evidence(champion: Champion, tags: set[str]) -> tuple[str, str]:
    for skill_name, description in champion.skills:
        if tags_for(description) & tags:
            return skill_name, description
    if "引导" in tags:
        for skill_name, description in champion.skills:
            if skill_name.startswith("R "):
                return skill_name, description
    if "旋转" in tags:
        for skill_name, description in champion.skills:
            if not skill_name.startswith("被动"):
                return skill_name, description
    return "英雄整体机制", "、".join(champion.roles) + "定位及基础属性"


def basic_skill_has(champion: Champion, tag: str) -> bool:
    return any(
        not skill_name.startswith("R ") and tag in tags_for(description)
        for skill_name, description in champion.skills
    )


def ally_protection(champion: Champion) -> bool:
    return any(
        re.search(r"友军|友方|队友", description) and ({"治疗", "护盾"} & tags_for(description))
        for _, description in champion.skills
    )


def ally_protection_count(champion: Champion) -> int:
    return sum(
        bool(re.search(r"友军|友方|队友", description) and ({"治疗", "护盾"} & tags_for(description)))
        for _, description in champion.skills
    )


def ally_skill_evidence(champion: Champion, tags: set[str]) -> tuple[str, str]:
    for skill_name, description in champion.skills:
        if re.search(r"友军|友方|队友", description) and tags_for(description) & tags:
            return skill_name, description
    return skill_evidence(champion, tags)


def hero_augment_candidates(champion: Champion, augment_names: set[str]) -> list[tuple[int, str, str]]:
    candidates: list[tuple[int, str, str]] = []
    stat_augments = {
        "歌利亚巨人", "坦克引擎", "重量级打击手", "更万用的瞄准镜",
        "溢流", "由心及物", "升级：无尽之刃",
    }

    def add(
        score: int,
        name: str,
        trigger_tags: set[str],
        benefit: str,
        condition: str = "",
        prefer_ally: bool = False,
    ):
        if name not in augment_names:
            return
        evidence_picker = ally_skill_evidence if prefer_ally else skill_evidence
        skill_name, skill_description = evidence_picker(champion, trigger_tags)
        actual_tags = tags_for(skill_description) & trigger_tags
        evidence = actual_tags or trigger_tags
        relation = "与该属性形成明确闭环" if name in stat_augments else f"能够稳定触发{name}"
        reason = f"{skill_name}具备{'/'.join(sorted(evidence))}机制，{relation}；{benefit}"
        if condition:
            reason += f"。条件：{condition}"
        candidates.append((score, name, reason + "。"))

    tags = champion.tags
    permanent_stack_champions = {
        "斯莫德", "维迦", "内瑟斯", "赛恩", "斯维因", "科加斯", "千珏",
        "巴德", "赛娜", "锤石", "奥瑞利安·索尔",
    }
    if champion.name in permanent_stack_champions:
        add(101, "叠角龙", {"技能伤害", "生命值"}, "英雄自身拥有永久成长层数，叠角龙会直接提高每次成长收益")
    if "召唤物" in tags:
        add(100, "仆从大师", {"召唤物"}, "强化召唤单位的体型、生命值和伤害")
    if "控制" in tags:
        add(96 if "坦克" in champion.roles else 91, "残忍", {"控制"}, "控制命中可以反复召唤彗星补充范围伤害")
        add(94 if "坦克" in champion.roles else 86, "巨像的勇气", {"控制"}, "控制命中后获得最大生命值加成护盾，提高进场容错")
        add(88, "扇巴掌", {"控制"}, "每次定身或缚地都会永久积累适应之力")
    protects_allies = ally_protection(champion)
    dedicated_support = champion.roles[0] == "辅助" or ally_protection_count(champion) >= 2
    if "治疗" in tags:
        add(91 if protects_allies else 98, "死亡之环", {"治疗"}, "高频治疗或生命回复会转化为对最近敌人的魔法伤害")
        add(87, "活力焕发", {"治疗", "技能伤害"}, "进一步提高持续作战中的自我回复")
    if "护盾" in tags:
        add(96, "强力护盾", {"护盾"}, "获得护盾后取得适应之力，攻防收益同步")
        add(92, "加固护盾", {"护盾"}, "直接放大护盾并在低生命值目标上获得更高收益")
    if protects_allies:
        support_adjustment = 0 if dedicated_support else -9
        add(99 + support_adjustment, "风语者的祝福", {"治疗", "护盾"}, "治疗和护盾同时赋予双抗，放大团队保护", prefer_ally=True)
        add(97 + support_adjustment, "灵魄炸弹", {"治疗", "护盾"}, "频繁保护队友可以快速充能群体治疗与护盾", prefer_ally=True)
        add(96 + support_adjustment, "全心为你", {"治疗", "护盾"}, "对友军的治疗和护盾直接提高30%", prefer_ally=True)
        add(94 + support_adjustment, "会心治疗", {"治疗", "护盾"}, "治疗和护盾获得暴击能力，适合高频保护技能", prefer_ally=True)
    if "持续伤害" in tags:
        add(100, "炼狱导管", {"持续伤害", "技能伤害"}, "多段持续伤害可以叠加灼烧并持续缩短基础技能冷却")
        add(96, "炽燃利息", {"持续伤害"}, "稳定持续伤害会直接转化为额外经济")
        add(92, "易损", {"持续伤害"}, "持续伤害与装备效果获得暴击能力")
    if "引导" in tags:
        add(96, "别停止引导", {"引导"}, "引导期间持续获得护盾，降低被打断或集火的风险")
    if champion.name in {"盖伦", "德莱厄斯", "卡特琳娜", "孙悟空", "莎弥拉", "泰达米尔", "贾克斯"}:
        add(100, "旋转至胜", {"旋转"}, "直接提高旋转技能30%伤害并提供30技能急速")
    if basic_skill_has(champion, "位移"):
        add(98, "全凭身法", {"位移"}, "高频位移技能获得100技能急速，显著提高追击与规避能力")
        add(90, "快中求稳", {"位移"}, "每次位移后获得护盾，适合反复进出战场")
        add(86, "狂徒豪气", {"位移"}, "连续位移可以叠加护甲和魔抗")
    if "普攻" in tags or "攻速" in tags:
        add(96, "双刀流", {"普攻", "攻速"}, "额外弩箭可重复触发攻击特效，并提高总攻击速度")
        add(92, "台风", {"普攻"}, "攻击扩散到额外目标并附带命中效果")
        add(88, "点亮他们！", {"普攻"}, "高攻速能更频繁触发第四次攻击的额外伤害")
    if "暴击" in tags:
        add(97, "暴击律动", {"暴击", "普攻"}, "暴击会持续叠加攻击速度，形成攻速与暴击正反馈")
        add(93, "升级：无尽之刃", {"暴击"}, "无尽之刃进一步放大高暴击率体系")
    if "法师" in champion.roles or ("射手" not in champion.roles and "普攻" not in tags):
        add(94, "大法师", {"技能伤害"}, "连续施法可以随机返还其他技能冷却，改善技能循环")
        add(91, "魔法飞弹", {"技能伤害"}, "技能命中会追加多枚真实伤害飞弹")
        add(89, "珠光护手", {"技能伤害", "暴击"}, "技能获得暴击能力，尤其适合多段或高倍率技能")
    if "法力值" in tags and ("法师" in champion.roles or "射手" in champion.roles):
        add(97 if champion.name == "瑞兹" else 89, "溢流", {"法力值", "技能伤害"}, "最大法力值会继续放大技能伤害、治疗和护盾")
        add(95 if champion.name == "瑞兹" else 86, "由心及物", {"法力值", "生命值"}, "将法力值转化为最大生命值，提高容错")
    if "远程" in tags:
        max_range = max(
            [int(value) for value in re.findall(r"射程\s+(\d+)", " ".join(desc for _, desc in champion.skills))]
            or [champion.range]
        )
        if max_range >= 900:
            add(98, "老练狙神", {"攻击距离", "技能伤害"}, "远距离命中可返还大部分技能冷却")
        add(84, "更万用的瞄准镜", {"攻击距离"}, "额外攻击距离改善安全输出空间")
    if "坦克" in champion.roles or ({"生命值", "护甲", "魔抗"} <= tags):
        add(98, "歌利亚巨人", {"生命值"}, "最大生命值和适应之力同时提高，契合前排换血")
        add(96, "坦克引擎", {"生命值"}, "参与击杀永久增加体型与最大生命值")
        add(90, "重量级打击手", {"生命值", "普攻"}, "把最大生命值转化为普攻额外物理伤害")
    if "终极技能" in tags or "引导" in tags:
        add(88, "终极唤醒", {"终极技能"}, "释放终极技能后刷新基础技能，适合大招起手的连招")

    best: dict[str, tuple[int, str, str]] = {}
    for candidate in candidates:
        if candidate[1] not in best or candidate[0] > best[candidate[1]][0]:
            best[candidate[1]] = candidate
    ordered = sorted(best.values(), key=lambda item: (-item[0], item[1]))
    if len(ordered) < 3:
        fallbacks = [
            (80, "无限循环往复", "英雄依赖重复施法；固定急速与参与击杀成长可以稳定改善技能循环。"),
            (79, "属性叠属性！", "提供多个高阶属性锻造器，作为缺少直接机制海克斯时的泛用数值选择。"),
            (78, "炼狱龙魂", "攻击或技能均可触发额外伤害，适合作为通用补伤害选择。"),
        ]
        existing = {name for _, name, _ in ordered}
        ordered.extend(item for item in fallbacks if item[1] in augment_names and item[1] not in existing)
    return ordered[:5]


def hero_item_direction(champion: Champion, items: dict[str, Item]) -> list[str]:
    ally_spell_count = ally_protection_count(champion)
    combined_skills = " ".join(description for _, description in champion.skills)
    if champion.roles[0] == "辅助" or ally_spell_count >= 2:
        priorities = ["月石再生器", "流水法杖", "炽热香炉", "救赎"]
    elif champion.roles[0] == "坦克":
        priorities = ["心之钢", "日炎圣盾", "璀璨回响", "振奋盔甲", "无终恨意"]
    elif champion.roles[0] == "射手":
        priorities = ["无尽之刃", "魔宗", "破败王者之刃", "幻影之舞"]
    elif "暴击" in champion.tags and "普攻" in champion.tags:
        priorities = ["无尽之刃", "幻影之舞", "破败王者之刃", "鬼索的狂暴之刃"]
    elif "法师" in champion.roles and re.search(r"最大法力值|法力值.{0,8}(?:提升|伤害|护盾)", combined_skills):
        priorities = ["大天使之杖", "时光之杖", "卢登的回声", "灭世者的死亡之帽"]
    elif "持续伤害" in champion.tags:
        priorities = ["兰德里的折磨", "黯炎火炬", "裂隙制造者", "瑞莱的冰晶节杖"]
    elif "法师" in champion.roles:
        priorities = ["卢登的回声", "灭世者的死亡之帽", "影焰", "大天使之杖"]
    elif "战士" in champion.roles or "刺客" in champion.roles:
        priorities = ["三相之力", "黑色切割者", "朔极之矛", "破败王者之刃"]
    else:
        priorities = ["朔极之矛", "心之钢", "卢登的回声"]
    result = []
    for name in priorities:
        if name in items and name not in result:
            result.append(name)
        if len(result) == 4:
            break
    return result or [name for name in ["朔极之矛", "心之钢", "卢登的回声"] if name in items]


def hero_avoidance(champion: Champion) -> str:
    if "远程" in champion.tags:
        return "【亮出你的剑】会牺牲攻击距离；除非明确转为近战玩法，否则会削弱原本的安全输出优势。"
    if "近战" in champion.tags and "普攻" not in champion.tags:
        return "纯攻击距离或纯暴击海克斯缺少稳定触发基础；优先保证技能循环与生存。"
    if "终极技能" in champion.tags or "引导" in champion.tags:
        return "【回归基本功】会封印终极技能；该英雄高度依赖大招时不应选择。"
    return "不要仅按阶位选择；若海克斯无法由技能稳定触发，通常不如直接属性或生存选项。"


def build_hero_guide(champions: list[Champion], augments: list[Augment], items: dict[str, Item]) -> str:
    augment_names = {augment.name for augment in augments}
    lines = [
        "# 英雄联盟海克斯大乱斗：英雄与海克斯搭配指南",
        "",
        "> 数据基线：国服 26.13；整理日期：2026 年 6 月 25 日。",
        f"> 覆盖英雄：{len(champions)}；可用海克斯：{len(augments)}。",
        "",
        "## 使用方法",
        "",
        "- 推荐依据是技能触发、属性转化、施法频率和生存代价，不代表固定胜率排行。",
        "- “核心”表示存在直接触发或明确属性闭环；“条件型”表示需要特定出装、技能强化目标或阵容。",
        "- 技能型海克斯的实际数值可能根据被强化技能动态变化。",
        "",
        "## 机制索引",
        "",
    ]
    index_tags = ["普攻", "暴击", "持续伤害", "治疗", "护盾", "控制", "位移", "召唤物", "生命值", "法力值", "终极技能"]
    for tag in index_tags:
        names = [champion.name for champion in champions if tag in champion.tags]
        lines.append(f"- **{tag}**：{'、'.join(names)}")
    lines.extend(["", "## 全英雄搭配", ""])
    for champion in champions:
        recommendations = hero_augment_candidates(champion, augment_names)
        core = recommendations[: min(4, len(recommendations))]
        conditional = recommendations[min(4, len(recommendations)):]
        role_text = " / ".join(champion.roles)
        mechanism_tags = [
            tag for tag in ["普攻", "攻击特效", "暴击", "持续伤害", "控制", "位移", "治疗", "护盾", "召唤物", "法力值", "引导", "旋转"]
            if tag in champion.tags
        ]
        lines.extend(
            [
                f"### {champion.title} · {champion.name}",
                f"- **定位与机制**：{role_text}；攻击距离 {champion.range}；主要机制为{'、'.join(mechanism_tags) or '技能伤害与基础属性成长'}。",
                "- **核心海克斯**：",
            ]
        )
        for _, name, reason in core:
            lines.append(f"  - **{name}**：{reason}")
        if conditional:
            lines.append("- **条件型选择**：")
            for _, name, reason in conditional:
                lines.append(f"  - **{name}**：{reason}")
        else:
            lines.append("- **条件型选择**：优先根据阵容补充生存、穿透或属性锻造类海克斯。")
        equipment = hero_item_direction(champion, items)
        lines.append(f"- **装备方向**：{'、'.join(equipment)}。这些装备用于放大上述核心机制，而非固定六神装。")
        lines.append(f"- **避坑提示**：{hero_avoidance(champion)}")
        lines.append("")
    return "\n".join(lines)


def augment_item_names(augment: Augment, items: dict[str, Item]) -> list[str]:
    if augment.name in NO_REQUIRED_ITEMS:
        return []
    if augment.name in EXPLICIT_ITEMS:
        return [name for name in EXPLICIT_ITEMS[augment.name] if name in items]
    result = []
    for tag in [
        "持续伤害", "暴击", "攻击特效", "普攻", "攻速", "治疗", "护盾",
        "生命值", "护甲", "魔抗", "法力值", "技能急速", "控制", "减速",
        "位移", "移速", "攻击距离", "召唤物", "终极技能", "攻击力", "法强", "技能伤害",
    ]:
        if tag not in augment.tags:
            continue
        for name in ITEM_PREFERENCES.get(tag, []):
            if name in items and name not in result:
                result.append(name)
            if len(result) == 3:
                return result
    return result


def item_link_reason(augment: Augment, names: list[str], items: dict[str, Item]) -> str:
    if not names:
        return "该海克斯主要改变召唤师技能、地图交互或随机资源，不依赖特定装备；按英雄本身的主属性与阵容需求出装。"
    if augment.name.startswith("升级：") or augment.name.startswith("任务："):
        return f"{'、'.join(names)}是该海克斯的直接前置或升级对象；先完成指定装备条件，才能兑现海克斯的核心收益。"
    if augment.name == "叠角龙":
        return "心之钢、狂妄和时光之杖都包含可成长层数或成长过程；叠角龙会提高永久叠层收益，适合围绕单一成长轴构筑。"
    if augment.name == "死亡之环":
        return "振奋盔甲放大治疗与回复，狂徒铠甲提供脱战回复，无终恨意在近身承伤时持续治疗；这些回复都能被死亡之环转化为伤害。"
    if augment.name in {"风语者的祝福", "灵魄炸弹", "全心为你"}:
        return f"{'、'.join(names)}提高治疗、护盾或团队增益频率，使该海克斯更快、更稳定地作用于多名友军。"
    if augment.name == "仆从大师":
        return "兰德里的折磨和瑞莱的冰晶节杖放大召唤物的持续压制，纳什之牙适合能协同普攻或高频命中的召唤体系。"
    if augment.name in {"由心及物", "溢流", "注魔"}:
        return f"{'、'.join(names)}提供大量法力值或法力成长，直接扩大该海克斯的生命值、伤害或技能效能转化。"
    common = augment.tags & set().union(*(items[name].tags for name in names))
    shared = "、".join(sorted(common)) if common else "伤害或生存属性"
    return f"{augment.name}依赖或提供{shared}；{'、'.join(names)}继续补充相同属性、提高触发频率或完成指定装备条件。"


def augment_applicability(augment: Augment) -> str:
    if "雪球" in augment.tags:
        return "携带雪球的近战开团英雄、需要快速贴脸的坦克和依赖雪球进场的爆发英雄"
    if augment.name in NO_REQUIRED_ITEMS:
        return "能够利用对应任务、召唤师技能或地图机制的英雄"
    if augment.name in {"风语者的祝福", "灵魄炸弹", "全心为你", "会心治疗"}:
        return "能够高频治疗或护盾友军的保护型辅助和法辅"
    if augment.name == "仆从大师":
        return "召唤师、炮台英雄、分身或宠物英雄"
    mapping = [
        ("治疗", "治疗型辅助、自我回复战士和吸血坦克"),
        ("护盾", "护盾辅助、进场坦克和带自盾的法师/战士"),
        ("召唤物", "召唤师、炮台英雄、分身或宠物英雄"),
        ("持续伤害", "持续输出法师、灼烧坦克和多段伤害英雄"),
        ("暴击", "暴击射手、暴击近战以及技能暴击流法师"),
        ("普攻", "普攻核心射手、攻击特效战士和高攻速近战"),
        ("控制", "开团坦克、控制法师和保护型辅助"),
        ("位移", "刺客、突进战士和高机动射手"),
        ("法力值", "高法力英雄以及能把法力转化为伤害或生命的英雄"),
        ("生命值", "坦克、重装战士和生命值转输出英雄"),
        ("技能急速", "依赖技能循环或终极技能节奏的英雄"),
        ("法强", "法师和具有法强收益的混合英雄"),
        ("攻击力", "物理战士、刺客和射手"),
    ]
    for tag, text in mapping:
        if tag in augment.tags:
            return text
    return "能够稳定满足该海克斯触发条件的英雄"


def augment_limits(augment: Augment) -> str:
    if augment.name in DIRECT_ITEM_REQUIREMENTS:
        return "存在明确装备前置；未完成指定装备时，海克斯的主要收益无法兑现。"
    if augment.name in NO_REQUIRED_ITEMS:
        return "没有固定装备闭环，收益更依赖英雄机制、地图时机或任务完成度。"
    if augment.name == "叠角龙":
        return "只放大被系统认定为永久层数的成长；普通临时增益和会在战斗后清空的层数不计入。"
    if augment.name == "仆从大师":
        return "必须确认英雄单位会被系统识别为召唤物；普通技能飞弹、一次性特效和部分不可控单位不一定受益。"
    if "暴击" in augment.tags:
        return "需要持续投入暴击率；若英雄缺少暴击收益或无法安全输出，装备槽利用率会下降。"
    if "攻击距离" in augment.tags:
        return "近远程收益不同；选择前需确认攻击距离变化不会破坏原有输出方式。"
    if "治疗" in augment.tags or "护盾" in augment.tags:
        return "会受到重伤、护盾削减及爆发伤害影响；不能替代必要的抗性与站位。"
    if "生命值" in augment.tags:
        return "堆生命值仍需根据敌方伤害类型补足护甲或魔抗，避免只有血量没有有效减伤。"
    if "技能急速" in augment.tags:
        return "技能急速存在边际收益递减；法力、能量或施法窗口不足时，不应盲目继续堆叠。"
    return "装备只负责放大属性，仍需确保英雄本身能够稳定触发该海克斯。"


def build_augment_guide(augments: list[Augment], items: dict[str, Item]) -> str:
    lines = [
        "# 英雄联盟海克斯大乱斗：海克斯与装备搭配指南",
        "",
        "> 数据基线：国服 26.13；整理日期：2026 年 6 月 25 日。",
        f"> 覆盖当前可验证海克斯：{len(augments)}。",
        "",
        "## 使用方法",
        "",
        "- 核心装备优先满足海克斯的直接前置、属性转化或触发频率需求。",
        "- 标注“无刚需装备”并不表示海克斯弱，而是其收益主要来自英雄技能、任务或地图机制。",
        "- 装备选择仍需根据敌方护甲、魔抗、重伤需求和自身生存空间调整。",
        "",
        "## 机制目录",
        "",
    ]
    for group in GROUPS:
        names = [augment.name for augment in augments if augment.group == group]
        lines.append(f"- **{group}**（{len(names)}）：{'、'.join(names)}")
    lines.append("")
    for group in GROUPS:
        grouped = [augment for augment in augments if augment.group == group]
        lines.extend([f"## {group}", ""])
        for augment in grouped:
            names = augment_item_names(augment, items)
            labels = "、".join(sorted(augment.tags)) or "特殊机制"
            lines.extend(
                [
                    f"### {augment.name}（{augment.tier}）",
                    f"- **效果摘要**：{augment.description}",
                    f"- **属性标签**：{labels}。",
                    f"- **核心装备**：{'、'.join(names) if names else '无刚需装备'}。",
                    f"- **联动链路**：{item_link_reason(augment, names, items)}",
                    f"- **适用英雄类型**：{augment_applicability(augment)}。",
                    f"- **限制与冲突**：{augment_limits(augment)}",
                    "",
                ]
            )
    lines.extend(["## 海克斯名称索引", ""])
    for augment in sorted(augments, key=lambda value: value.name):
        lines.append(f"- **{augment.name}**：{augment.group}")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    champions = parse_champions()
    augments = parse_augments()
    items = parse_items()
    HERO_OUTPUT.write_text(build_hero_guide(champions, augments, items), encoding="utf-8")
    AUGMENT_OUTPUT.write_text(build_augment_guide(augments, items), encoding="utf-8")
    print(f"英雄指南：{len(champions)} 位英雄 → {HERO_OUTPUT.name}")
    print(f"装备指南：{len(augments)} 个海克斯 → {AUGMENT_OUTPUT.name}")


if __name__ == "__main__":
    main()
