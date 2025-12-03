"""
验证 artists_all.json 中每页艺术家数量
检查除最后一页外是否都是20个艺术家
"""

import json
from collections import defaultdict

JSON_FILE = "artists_all.json"


def verify_artists_count():
    """验证每页艺术家数量"""

    # 读取JSON
    print(f"📖 读取文件: {JSON_FILE}\n")
    with open(JSON_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 按字母分组
    letter_pages = defaultdict(list)
    for key, artists in data.items():
        letter = key.split('-')[0]
        page_num = int(key.split('-')[1])
        letter_pages[letter].append({
            'key': key,
            'page': page_num,
            'count': len(artists)
        })

    # 对每个字母的页面按页码排序
    for letter in letter_pages:
        letter_pages[letter].sort(key=lambda x: x['page'])

    print("=" * 80)
    print("验证结果")
    print("=" * 80)

    total_issues = 0
    total_pages = 0

    for letter in sorted(letter_pages.keys()):
        pages = letter_pages[letter]
        total_pages += len(pages)

        print(f"\n📝 字母 [{letter}] - 共 {len(pages)} 页")
        print("-" * 80)

        issues = []

        for i, page_info in enumerate(pages):
            is_last = (i == len(pages) - 1)
            count = page_info['count']
            key = page_info['key']

            # 检查规则：非最后一页应该是20个
            if not is_last and count != 20:
                issues.append(f"  ❌ {key}: {count} 个艺术家 (应为20)")
                total_issues += 1
            elif is_last:
                if count == 20:
                    print(f"  ✓ {key}: {count} 个艺术家 (最后一页，恰好20个)")
                else:
                    print(f"  ✓ {key}: {count} 个艺术家 (最后一页)")
            else:
                print(f"  ✓ {key}: {count} 个艺术家")

        # 显示问题
        if issues:
            print("\n  ⚠️  发现异常:")
            for issue in issues:
                print(issue)

    # 总结
    print("\n" + "=" * 80)
    print("📊 总结")
    print("=" * 80)
    print(f"总页数: {total_pages}")
    print(f"总字母数: {len(letter_pages)}")

    if total_issues == 0:
        print("✅ 验证通过！除最后一页外，所有页面都是20个艺术家")
    else:
        print(f"❌ 发现 {total_issues} 个异常页面（非最后一页但不是20个艺术家）")

    # 详细统计
    print("\n📈 每个字母的详细统计:")
    print("-" * 80)
    for letter in sorted(letter_pages.keys()):
        pages = letter_pages[letter]
        total_artists = sum(p['count'] for p in pages)
        last_page_count = pages[-1]['count']
        print(f"{letter}: {len(pages)} 页, 共 {total_artists} 个艺术家, 最后一页 {last_page_count} 个")


if __name__ == "__main__":
    try:
        verify_artists_count()
    except FileNotFoundError:
        print(f"❌ 文件不存在: {JSON_FILE}")
    except json.JSONDecodeError:
        print(f"❌ JSON 格式错误")
    except Exception as e:
        print(f"❌ 发生错误: {e}")
        import traceback

        traceback.print_exc()