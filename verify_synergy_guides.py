#!/usr/bin/env python3
"""Verify coverage and referential integrity of generated synergy guides."""

from __future__ import annotations

import re
from pathlib import Path

from generate_synergy_guides import parse_augments, parse_champions, parse_items


ROOT = Path(__file__).parent
HERO_GUIDE = ROOT / "英雄与海克斯搭配指南.md"
AUGMENT_GUIDE = ROOT / "海克斯与装备搭配指南.md"


def fail(message: str) -> None:
    raise AssertionError(message)


def main() -> None:
    champions = parse_champions()
    augments = parse_augments()
    items = parse_items()
    hero_text = HERO_GUIDE.read_text(encoding="utf-8")
    augment_text = AUGMENT_GUIDE.read_text(encoding="utf-8")

    expected_heroes = {f"{champion.title} · {champion.name}" for champion in champions}
    actual_heroes = set(re.findall(r"^### (.+? · .+)$", hero_text, re.M))
    if actual_heroes != expected_heroes:
        fail(
            f"英雄集合不一致；缺少={sorted(expected_heroes - actual_heroes)}，"
            f"额外={sorted(actual_heroes - expected_heroes)}"
        )

    expected_augments = {augment.name for augment in augments}
    actual_augments = set(
        re.findall(r"^### (.+?)（(?:白银阶|黄金阶|棱彩阶)）$", augment_text, re.M)
    )
    if actual_augments != expected_augments:
        fail(
            f"海克斯集合不一致；缺少={sorted(expected_augments - actual_augments)}，"
            f"额外={sorted(actual_augments - expected_augments)}"
        )

    hero_references = set(re.findall(r"  - \*\*(.+?)\*\*：", hero_text))
    unknown_augments = hero_references - expected_augments
    if unknown_augments:
        fail(f"英雄指南引用了无效海克斯：{sorted(unknown_augments)}")

    item_names = set(items)
    hero_item_lines = re.findall(r"^- \*\*装备方向\*\*：(.+?)。这些装备", hero_text, re.M)
    unknown_hero_items = {
        name
        for line in hero_item_lines
        for name in line.split("、")
        if name not in item_names
    }
    if unknown_hero_items:
        fail(f"英雄指南引用了无效装备：{sorted(unknown_hero_items)}")

    item_lines = re.findall(r"^- \*\*核心装备\*\*：(.+?)。$", augment_text, re.M)
    unknown_items = set()
    for line in item_lines:
        if line == "无刚需装备":
            continue
        for name in line.split("、"):
            if name not in item_names:
                unknown_items.add(name)
    if unknown_items:
        fail(f"装备指南引用了无效装备：{sorted(unknown_items)}")

    hero_blocks = re.split(r"^### ", hero_text, flags=re.M)[1:]
    for block in hero_blocks:
        if "**核心海克斯**" not in block or "**避坑提示**" not in block:
            fail(f"英雄条目字段不完整：{block.splitlines()[0]}")
        recommendations = re.findall(r"^  - \*\*(.+?)\*\*：(.+)$", block, re.M)
        if not 3 <= len(recommendations) <= 5:
            fail(f"英雄推荐数量异常：{block.splitlines()[0]} → {len(recommendations)}")
        for name, reason in recommendations:
            if "；" not in reason or len(reason) < 30:
                fail(f"推荐理由不完整：{block.splitlines()[0]} / {name}")

    augment_blocks = re.split(
        r"^### .+?（(?:白银阶|黄金阶|棱彩阶)）$", augment_text, flags=re.M
    )[1:]
    required_fields = ["效果摘要", "属性标签", "核心装备", "联动链路", "适用英雄类型", "限制与冲突"]
    for block in augment_blocks:
        if any(f"**{field}**" not in block for field in required_fields):
            fail("海克斯条目字段不完整")

    placeholder_pattern = r"@[^@]+@|%i:|<[^>]+>|\bTBD\b|\bTODO\b|未公开完整提示|！。|\.。"
    if re.search(placeholder_pattern, hero_text + augment_text, re.I):
        fail("发现客户端占位符或未完成文本")

    print(f"英雄覆盖：{len(actual_heroes)}/{len(expected_heroes)}")
    print(f"海克斯覆盖：{len(actual_augments)}/{len(expected_augments)}")
    print("当前海克斯名称引用：通过")
    print("装备名称引用：通过")
    print("理由完整性：通过")
    print("占位符检查：通过")


if __name__ == "__main__":
    main()
