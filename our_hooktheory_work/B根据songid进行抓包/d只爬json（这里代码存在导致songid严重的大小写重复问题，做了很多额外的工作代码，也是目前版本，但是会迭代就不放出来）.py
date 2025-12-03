#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HookTheory 数据下载工具
适用于海外服务器，无需代理
"""
import requests
import re
import json
import os
import time
import sys


def a输入链接获取songId(url):
    """从URL中提取songId"""
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        song_ids = re.findall(r'idOfSong=([^&"]+)', response.text)
        return song_ids
    except Exception as e:
        print(f"✗ 获取songId失败: {e}")
        return []


def fetch_song_data(song_id, base_url, fields):
    """获取单个歌曲的数据"""
    url = f"{base_url}/{song_id}"
    params = {"fields": fields}

    print(f"正在请求: {song_id}")
    print(f"URL: {url}?fields={fields}")

    try:
        response = requests.get(url, params=params, timeout=30)

        if response.status_code == 200:
            print(f"✓ 成功 ({response.status_code})")
            return response.json()
        else:
            print(f"✗ 错误: HTTP {response.status_code}")
            print(f"  响应: {response.text[:200]}")
            return None

    except requests.exceptions.Timeout:
        print(f"✗ 超时错误")
        return None
    except requests.exceptions.RequestException as e:
        print(f"✗ 请求错误: {e}")
        return None


def save_response(output_dir, song_id, data):
    """保存响应数据到文件"""
    if data is None:
        return False

    filepath = os.path.join(output_dir, f"{song_id}.json")

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"✓ 已保存: {filepath}\n")
        return True
    except Exception as e:
        print(f"✗ 保存失败: {e}")
        return False


def bsongid2json(IDS, base_url, fields, output_dir):
    """批量下载songId对应的json数据"""
    print("=" * 60)
    print("HookTheory API 数据获取")
    print("=" * 60)
    print()

    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)

    # 配置信息
    print(f"配置:")
    print(f"  输出目录: {output_dir}/")
    print(f"  总共 {len(IDS)} 个ID")
    print()

    # 获取数据
    success_count = 0
    fail_count = 0

    for i, song_id in enumerate(IDS, 1):
        print(f"[{i}/{len(IDS)}] ", end="")

        data = fetch_song_data(song_id, base_url, fields)

        if save_response(output_dir, song_id, data):
            success_count += 1
        else:
            fail_count += 1

        # 避免请求过快
        if i < len(IDS):
            time.sleep(1)

    # 总结
    print("=" * 60)
    print(f"完成!")
    print(f"  成功: {success_count}")
    print(f"  失败: {fail_count}")
    print(f"  文件保存在: {output_dir}/")
    print("=" * 60)


def main():
    """主函数"""
    # 配置
    BASE_URL = "https://api.hooktheory.com/v1/songs/public"
    FIELDS = "ID,xmlData,song,jsonData"
    OUTPUT_DIR = "api_responses"

    print("=" * 60)
    print("  HookTheory 数据批量下载工具")
    print("  (海外服务器版本 - 无需代理)")
    print("=" * 60)
    print()

    # 检查抓包样例.txt文件
    input_file = '抓包样例.txt'

    if not os.path.exists(input_file):
        print(f"[错误] 找不到 '{input_file}' 文件")
        print(f"请在程序同目录下创建该文件，并添加要下载的链接")
        print()
        print(f"示例格式:")
        print(f"https://www.hooktheory.com/theorytab/view/artist/song1")
        print(f"https://www.hooktheory.com/theorytab/view/artist/song2")
        input("\n按回车键退出...")
        return

    # 读取链接
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            urls = f.readlines()

        # 过滤空行和注释
        urls = [url.strip() for url in urls if url.strip() and not url.strip().startswith('#')]

        if not urls:
            print(f"[错误] '{input_file}' 文件中没有有效的链接")
            print(f"请添加至少一个链接（每行一个）")
            input("\n按回车键退出...")
            return

        print(f"共找到 {len(urls)} 个链接")
        print()

        # 遍历处理每个链接
        total_success = 0
        total_fail = 0
        total_songs = 0

        for index, url in enumerate(urls, 1):
            print(f"\n{'=' * 60}")
            print(f"[{index}/{len(urls)}] 处理链接: {url}")
            print(f"{'=' * 60}")

            try:
                # 获取songId
                IDS = a输入链接获取songId(url)

                if not IDS:
                    print(f"✗ 未找到 songId，跳过此链接")
                    total_fail += 1
                    continue

                print(f"获取到 {len(IDS)} 个 songId: {IDS}")
                total_songs += len(IDS)

                # 转换为json
                bsongid2json(IDS, BASE_URL, FIELDS, OUTPUT_DIR)
                total_success += 1
                print(f"✓ 链接处理完成")

            except Exception as e:
                print(f"✗ 处理失败: {e}")
                total_fail += 1
                continue

        # 最终总结
        print("\n" + "=" * 60)
        print("  所有任务完成！")
        print("=" * 60)
        print(f"  处理链接数: {len(urls)}")
        print(f"  成功: {total_success} 个链接")
        print(f"  失败: {total_fail} 个链接")
        print(f"  下载歌曲: {total_songs} 首")
        print(f"  数据保存在: {OUTPUT_DIR}/")
        print("=" * 60)

    except FileNotFoundError:
        print(f"[错误] 找不到 '{input_file}' 文件")
    except Exception as e:
        print(f"[错误] 发生异常: {e}")
        import traceback
        traceback.print_exc()

    input("\n按回车键退出...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n[严重错误] {e}")
        import traceback

        traceback.print_exc()
        input("\n按回车键退出...")
        sys.exit(1)