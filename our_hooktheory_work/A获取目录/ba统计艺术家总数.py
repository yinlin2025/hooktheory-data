"""
统计 artists_all.json 中的艺术家总数
"""

import json

JSON_FILE = "artists_all.json"


def count_artists():
    """统计艺术家总数"""

    print(f"📖 读取文件: {JSON_FILE}\n")
    with open(JSON_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 统计总数
    total_artists = 0
    total_pages = len(data)

    # 按字母分组统计
    from collections import defaultdict
    letter_stats = defaultdict(lambda: {'pages': 0, 'artists': 0})

    for key, artists in data.items():
        letter = key.split('-')[0]
        count = len(artists)
        total_artists += count
        letter_stats[letter]['pages'] += 1
        letter_stats[letter]['artists'] += count

    print("=" * 70)
    print("📊 艺术家统计")
    print("=" * 70)

    print(f"\n🎯 总计:")
    print(f"   总页数: {total_pages}")
    print(f"   总艺术家数: {total_artists}")

    print(f"\n📈 按字母统计:")
    print("-" * 70)
    print(f"{'字母':<6} {'页数':<8} {'艺术家数':<12} {'平均每页':<10}")
    print("-" * 70)

    for letter in sorted(letter_stats.keys()):
        stats = letter_stats[letter]
        avg = stats['artists'] / stats['pages'] if stats['pages'] > 0 else 0
        print(f"{letter:<6} {stats['pages']:<8} {stats['artists']:<12} {avg:.1f}")

    print("=" * 70)


if __name__ == "__main__":
    try:
        count_artists()
    except FileNotFoundError:
        print(f"❌ 文件不存在: {JSON_FILE}")
    except Exception as e:
        print(f"❌ 发生错误: {e}")
        import traceback

        traceback.print_exc()