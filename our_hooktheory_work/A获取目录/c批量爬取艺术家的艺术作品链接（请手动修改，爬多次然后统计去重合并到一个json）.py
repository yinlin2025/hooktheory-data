import requests
from bs4 import BeautifulSoup
import json
import time
from urllib.parse import urljoin


def extract_theorytab_links(url):
    """
    从给定的URL中提取所有包含/theorytab/view/的链接
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        response.encoding = 'utf-8'

        soup = BeautifulSoup(response.text, 'html.parser')

        links = []
        base_url = 'https://www.hooktheory.com'

        # 查找所有包含/theorytab/view/的链接
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            if '/theorytab/view/' in href:
                full_url = urljoin(base_url, href)
                # 提取歌曲名称
                song_name = a_tag.get('title', '').replace(f' by {extract_artist_name(url)}', '')
                links.append({
                    'url': full_url,
                    'title': song_name
                })

        # 去重（基于URL）
        seen_urls = set()
        unique_links = []
        for link in links:
            if link['url'] not in seen_urls:
                seen_urls.add(link['url'])
                unique_links.append(link)

        return unique_links

    except Exception as e:
        print(f"  错误: {e}")
        return []


def extract_artist_name(url):
    """从URL中提取艺术家名称"""
    parts = url.rstrip('/').split('/')
    return parts[-1] if parts else ''


def load_artists(filename='artists_all.json'):
    """加载艺术家数据"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"加载文件错误: {e}")
        return {}


def save_artists(data, filename='artists_with_songs.json'):
    """保存艺术家数据"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"✓ 数据已保存到 {filename}")
    except Exception as e:
        print(f"保存文件错误: {e}")


def crawl_artists_songs(input_file='artists_all.json', output_file='artists_with_songs.json'):
    """
    爬取所有艺术家的歌曲链接
    """
    # 加载原始数据
    artists_data = load_artists(input_file)

    # 创建结果字典（如果输出文件已存在，则加载它以支持断点续传）
    try:
        with open(output_file, 'r', encoding='utf-8') as f:
            result_data = json.load(f)
        print(f"从现有文件 {output_file} 继续...")
    except:
        result_data = {}

    total_artists = sum(len(artists) for artists in artists_data.values())
    processed_count = 0
    save_counter = 0

    print(f"开始爬取 {total_artists} 位艺术家的作品...")
    print("=" * 60)

    # 遍历每个分类
    for category, artists in artists_data.items():
        if category not in result_data:
            result_data[category] = []

        # 遍历该分类下的每个艺术家
        for i, artist in enumerate(artists):
            processed_count += 1
            artist_name = artist['name']
            artist_url = artist['url']

            # 检查是否已经爬取过
            already_processed = any(
                a['name'] == artist_name and 'songs' in a
                for a in result_data[category]
            )

            if already_processed:
                print(f"[{processed_count}/{total_artists}] ⊙ 跳过已处理: {artist_name}")
                continue

            print(f"[{processed_count}/{total_artists}] ► 正在爬取: {artist_name}")
            print(f"  URL: {artist_url}")

            # 爬取歌曲链接
            songs = extract_theorytab_links(artist_url)

            # 添加歌曲信息到艺术家数据
            artist_with_songs = {
                'name': artist_name,
                'url': artist_url,
                'songs': songs,
                'song_count': len(songs)
            }

            # 更新或添加到结果数据
            existing_index = next(
                (idx for idx, a in enumerate(result_data[category]) if a['name'] == artist_name),
                None
            )

            if existing_index is not None:
                result_data[category][existing_index] = artist_with_songs
            else:
                result_data[category].append(artist_with_songs)

            print(f"  ✓ 找到 {len(songs)} 首歌曲")

            save_counter += 1

            # 每处理3个艺术家保存一次
            if save_counter >= 3:
                save_artists(result_data, output_file)
                save_counter = 0
                print(f"  💾 已保存进度 ({processed_count}/{total_artists})")

            # 添加延迟，避免请求过快
            time.sleep(1)
            print("-" * 60)

    # 最后保存一次
    save_artists(result_data, output_file)

    print("=" * 60)
    print(f"✓ 完成! 共处理 {processed_count} 位艺术家")
    print(f"✓ 结果已保存到 {output_file}")

    # 统计信息
    total_songs = sum(
        artist['song_count']
        for category in result_data.values()
        for artist in category
    )
    print(f"✓ 总共找到 {total_songs} 首歌曲")


def main():
    crawl_artists_songs(
        input_file='artists_all.json',
        output_file='artists_with_songs.json'
    )


if __name__ == '__main__':
    main()