"""
补充指定页面的艺术家数据
"""

import requests
from bs4 import BeautifulSoup
import json
import time

JSON_FILE = "artists_all.json"
BASE_URL = "https://www.hooktheory.com/theorytab/artists/{letter}?page={page}"
DELAY = 1

# 需要补充的页面
PAGES_TO_FIX = ["B-29", "C-7", "C-23"]


def extract_artists(url):
    """提取单页艺术家信息"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        artists = []
        artist_cards = soup.find_all('li',
                                     class_=['overlay-trigger', 'round-t overlay-trigger', 'round-b overlay-trigger'])

        for card in artist_cards:
            link = card.find('a', href=True)
            if link:
                href = link['href']
                # 只处理艺术家链接
                if href.count('/') > 3:
                    name_tag = link.find('p', class_='song')
                    if name_tag:
                        name = name_tag.text.strip()
                        full_url = f"https://www.hooktheory.com{href}"
                        artists.append({
                            'name': name,
                            'url': full_url
                        })

        return artists

    except Exception as e:
        print(f"    ❌ 错误: {e}")
        return None


def fix_pages():
    """补充指定页面"""

    # 读取现有数据
    print(f"📖 读取文件: {JSON_FILE}")
    with open(JSON_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"✓ 已加载 {len(data)} 个页面\n")

    print("=" * 70)
    print(f"🔧 开始补充 {len(PAGES_TO_FIX)} 个页面")
    print("=" * 70)

    success_count = 0
    fail_count = 0

    for i, page_key in enumerate(PAGES_TO_FIX, 1):
        parts = page_key.split('-')
        letter = parts[0].lower()
        page = int(parts[1])

        url = BASE_URL.format(letter=letter, page=page)

        print(f"\n[{i}/{len(PAGES_TO_FIX)}] {page_key}")
        print(f"  URL: {url}")
        print(f"  原数据: {len(data.get(page_key, []))} 个艺术家")

        artists = extract_artists(url)

        if artists is not None:
            data[page_key] = artists
            print(f"  ✅ 成功获取 {len(artists)} 个艺术家:")
            for artist in artists:
                print(f"     • {artist['name']}")
            success_count += 1
        else:
            print(f"  ❌ 获取失败")
            fail_count += 1

        # 延迟
        if i < len(PAGES_TO_FIX):
            time.sleep(DELAY)

    # 保存数据
    print("\n" + "=" * 70)
    print("💾 保存数据...")
    with open(JSON_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✅ 数据已保存到: {JSON_FILE}")
    print("\n📊 统计:")
    print(f"  - 成功: {success_count}")
    print(f"  - 失败: {fail_count}")
    print("=" * 70)


if __name__ == "__main__":
    try:
        fix_pages()
    except FileNotFoundError:
        print(f"❌ 文件不存在: {JSON_FILE}")
    except Exception as e:
        print(f"❌ 发生错误: {e}")
        import traceback

        traceback.print_exc()