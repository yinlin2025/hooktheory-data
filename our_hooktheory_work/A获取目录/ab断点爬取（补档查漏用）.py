"""
批量爬取 Hooktheory 艺术家信息
根据 hooktheory.xlsx 中的字母和页码配置自动爬取所有页面
支持断点续爬和指定起始位置
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import openpyxl
from datetime import datetime
import os

# ==================== 配置区 ====================
EXCEL_FILE = "hooktheory.xlsx"
OUTPUT_FILE = "artists_all.json"
BASE_URL = "https://www.hooktheory.com/theorytab/artists/{letter}?page={page}"
DELAY = 1  # 每次请求间隔秒数，避免请求过快

# 设置起始位置 (留空则从头开始，格式: "C-5" 表示从C字母第5页开始)
START_FROM = "T-18"  # 例如: "C-5" 或 "" 表示从头开始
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

def load_existing_data():
    """加载已存在的JSON数据"""
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"📂 加载已存在数据: {len(data)} 个页面")
            return data
        except Exception as e:
            print(f"⚠️  无法加载已存在数据: {e}")
            return {}
    return {}

def parse_start_position(start_str):
    """解析起始位置字符串"""
    if not start_str:
        return None, None

    try:
        parts = start_str.upper().split('-')
        if len(parts) == 2:
            letter = parts[0].lower()
            page = int(parts[1])
            return letter, page
    except:
        pass

    print(f"⚠️  无效的起始位置格式: {start_str}，将从头开始")
    return None, None

def should_skip(current_letter, current_page, start_letter, start_page):
    """判断是否应该跳过当前页面"""
    if start_letter is None:
        return False

    # 字母顺序比较
    if current_letter < start_letter:
        return True
    elif current_letter == start_letter and current_page < start_page:
        return True

    return False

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

    # 加载已存在的数据
    all_data = load_existing_data()

    # 解析起始位置
    start_letter, start_page = parse_start_position(START_FROM)

    total_letters = len(config)
    total_pages = sum(config.values())
    current_page = 0
    skipped_pages = 0
    crawled_pages = 0

    print(f"\n🚀 开始爬取: {total_letters} 个字母, 共 {total_pages} 页")
    if start_letter:
        print(f"📍 起始位置: {start_letter.upper()}-{start_page}")
    print(f"⏰ 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    print("=" * 70)

    for letter, max_page in config.items():
        print(f"\n📝 字母 [{letter.upper()}] - 共 {max_page} 页")
        print("-" * 70)

        for page in range(1, max_page + 1):
            current_page += 1
            key = f"{letter.upper()}-{page}"

            # 检查是否应该跳过
            if should_skip(letter, page, start_letter, start_page):
                skipped_pages += 1
                print(f"[{current_page}/{total_pages}] {key} ⏭️  跳过 (未到起始位置)")
                continue

            url = BASE_URL.format(letter=letter, page=page)

            # 检查是否已存在
            if key in all_data:
                print(f"[{current_page}/{total_pages}] {key} ♻️  已存在 ({len(all_data[key])} 个艺术家) - 重新爬取")
            else:
                print(f"[{current_page}/{total_pages}] {key} ", end="", flush=True)

            artists = extract_artists(url)
            crawled_pages += 1

            if artists:
                all_data[key] = artists
                if key not in all_data or len(all_data[key]) != len(artists):
                    print(f"✓ 找到 {len(artists)} 个艺术家")
                for artist in artists:
                    print(f"    • {artist['name']}")
            else:
                all_data[key] = []
                print(f"⚠️  未找到艺术家")

            # 每爬取10页保存一次，防止数据丢失
            if crawled_pages % 10 == 0:
                save_json(all_data, OUTPUT_FILE, show_stats=False)
                print(f"    💾 已自动保存 (累计 {crawled_pages} 页)")

            # 延迟避免请求过快
            if page < max_page or letter != list(config.keys())[-1]:
                time.sleep(DELAY)

    print(f"\n📊 本次运行统计:")
    print(f"   - 跳过页数: {skipped_pages}")
    print(f"   - 爬取页数: {crawled_pages}")

    return all_data

def save_json(data, filename, show_stats=True):
    """保存为JSON"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    if show_stats:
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
        print("\n\n⚠️  用户中断，正在保存已爬取数据...")
        # 尝试保存已爬取的数据
        try:
            if 'data' in locals() and data:
                save_json(data, OUTPUT_FILE)
        except:
            pass
    except Exception as e:
        print(f"\n\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()