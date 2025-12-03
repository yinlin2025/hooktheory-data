"""
批量爬取 Hooktheory 艺术家信息
根据 aaa手工获取hooktheory.xlsx 中的字母和页码配置自动爬取所有页面
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import openpyxl
from datetime import datetime

# ==================== 配置区 ====================
EXCEL_FILE = "aaa手工获取hooktheory.xlsx"
OUTPUT_FILE = "artists_all.json"
BASE_URL = "https://www.hooktheory.com/theorytab/artists/{letter}?page={page}"
DELAY = 1  # 每次请求间隔秒数，避免请求过快
# ===============================================

def load_config():
    """从Excel读取配置"""
    print(f"📖 读取配置文件: {EXCEL_FILE}")
    wb = openpyxl.load_workbook(EXCEL_FILE)
    ws = wb.active

    config = {}
    for row in ws.iter_rows(min_row=1, values_only=True):
        # 跳过空行或数据不完整的行
        if not row[0] or not row[1]:
            continue

        try:
            letter = str(row[0]).strip().lower()
            total_pages = int(row[1])
            config[letter] = total_pages
            print(f"  {letter.upper()}: {total_pages} 页")
        except (ValueError, TypeError) as e:
            print(f"  ⚠️  跳过无效行: {row} - {e}")
            continue

    wb.close()
    return config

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
        artist_cards = soup.find_all('li', class_=['overlay-trigger', 'round-t overlay-trigger', 'round-b overlay-trigger'])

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
        return []

def crawl_all():
    """爬取所有页面"""
    config = load_config()

    if not config:
        print("❌ 未读取到有效配置，请检查 Excel 文件")
        return {}

    all_data = {}

    total_letters = len(config)
    total_pages = sum(config.values())
    current_page = 0

    print(f"\n🚀 开始爬取: {total_letters} 个字母, 共 {total_pages} 页")
    print(f"⏰ 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    print("=" * 70)

    for letter, max_page in config.items():
        print(f"\n📝 字母 [{letter.upper()}] - 共 {max_page} 页")
        print("-" * 70)

        for page in range(1, max_page + 1):
            current_page += 1
            url = BASE_URL.format(letter=letter, page=page)
            key = f"{letter.upper()}-{page}"

            print(f"[{current_page}/{total_pages}] {key} ", end="", flush=True)

            artists = extract_artists(url)

            if artists:
                all_data[key] = artists
                print(f"✓ 找到 {len(artists)} 个艺术家")
                for artist in artists:
                    print(f"    • {artist['name']}")
            else:
                all_data[key] = []
                print(f"⚠️  未找到艺术家")

            # 延迟避免请求过快
            if page < max_page or letter != list(config.keys())[-1]:
                time.sleep(DELAY)

    return all_data

def save_json(data, filename):
    """保存为JSON"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # 统计信息
    total_artists = sum(len(artists) for artists in data.values())
    print("\n" + "=" * 70)
    print(f"✅ 爬取完成!")
    print(f"📊 统计:")
    print(f"   - 总页数: {len(data)}")
    print(f"   - 总艺术家数: {total_artists}")
    print(f"   - 保存文件: {filename}")
    print(f"⏰ 结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

if __name__ == "__main__":
    try:
        data = crawl_all()
        if data:
            save_json(data, OUTPUT_FILE)
        else:
            print("❌ 没有数据可保存")
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
    except Exception as e:
        print(f"\n\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()