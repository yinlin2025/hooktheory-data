#!/usr/bin/env python3
"""
访问 HookTheory API 并保存响应数据
获取完整响应，使用响应中的 ID 作为文件名
支持重试失败的 ID
"""
import requests
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import RLock

# 配置
BASE_URL = "https://api.hooktheory.com/v1/songs/public"
OUTPUT_DIR = "output"
FAILED_FILE = "failed_ids.json"

# 并发设置
MAX_WORKERS = 20

# 用于线程安全的计数和失败列表
lock = RLock()
success_count = 0
fail_count = 0
failed_ids = []


def log(message):
    """及时输出日志"""
    print(message, flush=True)


def save_failed_ids():
    """保存失败的 ID 列表"""
    with lock:
        with open(FAILED_FILE, 'w', encoding='utf-8') as f:
            json.dump(failed_ids, f, indent=2, ensure_ascii=False)


def fetch_song_data(song_id):
    """
    获取单个歌曲的完整数据
    """
    url = f"{BASE_URL}/{song_id}"

    try:
        response = requests.get(
            url,
            timeout=30
        )

        if response.status_code == 200:
            return response.json()
        else:
            log(f"✗ {song_id}: HTTP {response.status_code}")
            return None

    except requests.exceptions.Timeout:
        log(f"✗ {song_id}: 超时错误")
        return None
    except requests.exceptions.RequestException as e:
        log(f"✗ {song_id}: 请求错误: {e}")
        return None


def save_response(data):
    """
    保存响应数据到文件
    """
    if data is None:
        return False, None

    response_id = data.get('ID')
    if not response_id:
        log(f"✗ 响应中没有 ID 字段")
        return False, None

    filename = f"{response_id}.json"
    filepath = os.path.join(OUTPUT_DIR, filename)

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    return True, response_id


def process_single_song(song_id, index, total):
    """
    处理单个歌曲ID
    """
    global success_count, fail_count, failed_ids

    log(f"[{index}/{total}] 正在请求: {song_id}")

    data = fetch_song_data(song_id)
    success, response_id = save_response(data)

    if success:
        with lock:
            success_count += 1
        log(f"✓ [{index}/{total}] {song_id} -> {response_id}.json 成功")
        return True
    else:
        with lock:
            fail_count += 1
            failed_ids.append(song_id)
        save_failed_ids()
        return False


def read_merged_results(filename='merged_results_with_ids.json'):
    """
    从 merged_results_with_ids.json 中读取数据
    """
    if not os.path.exists(filename):
        log(f"错误: 文件 {filename} 不存在!")
        return []

    with open(filename, 'r', encoding='utf-8') as f:
        data = json.load(f)

    return data


def read_failed_ids(filename='failed_ids.json'):
    """
    从 failed_ids.json 中读取失败的 ID 列表
    """
    if not os.path.exists(filename):
        log(f"错误: 文件 {filename} 不存在!")
        return []

    with open(filename, 'r', encoding='utf-8') as f:
        data = json.load(f)

    return data


def flatten_tasks(items):
    """
    将分组数据展平为单个任务列表
    """
    tasks = []

    for item in items:
        song_ids_dict = item.get('song_ids', {})
        tasks.extend(song_ids_dict.keys())

    # 去重
    seen = set()
    unique_tasks = []
    for song_id in tasks:
        if song_id not in seen:
            seen.add(song_id)
            unique_tasks.append(song_id)

    return unique_tasks


def bsongid2json(retry_mode=False):
    global success_count, fail_count, failed_ids

    log("=" * 60)
    if retry_mode:
        log("HookTheory API 数据获取 (重试失败的 ID)")
    else:
        log("HookTheory API 数据获取 (完整响应)")
    log("=" * 60)
    log("")

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 根据模式读取不同的数据源
    if retry_mode:
        tasks = read_failed_ids(FAILED_FILE)
        if not tasks:
            log("没有需要重试的数据")
            return
        log(f"从 {FAILED_FILE} 读取了 {len(tasks)} 个失败的 ID")
    else:
        items = read_merged_results('merged_results_with_ids.json')
        if not items:
            log("没有需要下载的数据")
            return
        tasks = flatten_tasks(items)
        log(f"总共 {len(items)} 组歌曲, {len(tasks)} 个唯一 ID")

    log(f"")
    log(f"配置:")
    log(f"  输出目录: {OUTPUT_DIR}/")
    log(f"  并发数: {MAX_WORKERS}")
    log(f"  任务数: {len(tasks)}")
    log(f"  失败列表保存: {FAILED_FILE}")
    log("")

    success_count = 0
    fail_count = 0
    failed_ids = []

    start_time = time.time()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {
            executor.submit(process_single_song, song_id, i, len(tasks)): song_id
            for i, song_id in enumerate(tasks, 1)
        }

        for future in as_completed(futures):
            song_id = futures[future]
            try:
                future.result()
            except Exception as e:
                log(f"✗ {song_id} 处理异常: {e}")
                with lock:
                    fail_count += 1
                    failed_ids.append(song_id)
                save_failed_ids()

    end_time = time.time()
    elapsed_time = end_time - start_time

    if failed_ids:
        save_failed_ids()

    log("")
    log("=" * 60)
    log(f"完成!")
    log(f"  成功: {success_count}")
    log(f"  失败: {fail_count}")
    log(f"  总耗时: {elapsed_time:.2f} 秒")
    if elapsed_time > 0:
        log(f"  平均速度: {len(tasks) / elapsed_time:.2f} 个/秒")
    log(f"  文件保存在: {OUTPUT_DIR}/")
    if failed_ids:
        log(f"  失败ID保存在: {FAILED_FILE}")
    log("=" * 60)


def print_usage():
    log("用法:")
    log("  python script.py          # 正常模式，读取 merged_results_with_ids.json")
    log("  python script.py --retry  # 重试模式，读取 failed_ids.json")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == '--retry' or sys.argv[1] == '-r':
            bsongid2json(retry_mode=True)
        elif sys.argv[1] == '--help' or sys.argv[1] == '-h':
            print_usage()
        else:
            log(f"未知参数: {sys.argv[1]}")
            print_usage()
    else:
        bsongid2json(retry_mode=False)
