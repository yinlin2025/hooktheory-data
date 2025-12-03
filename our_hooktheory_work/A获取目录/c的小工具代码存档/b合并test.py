import json

# 读取第一个 JSON 文件
with open('merged_results旧.json', 'r', encoding='utf-8') as f:
    data1 = json.load(f)

# 读取第二个 JSON 文件
with open('第三次.json', 'r', encoding='utf-8') as f:
    data2 = json.load(f)

# 将数据转换为以 URL 为键的字典
url_dict1 = {item['url']: set(item['song_ids']) for item in data1}
url_dict2 = {item['url']: set(item['song_ids']) for item in data2}

# 获取所有 URL
all_urls = set(url_dict1.keys()) | set(url_dict2.keys())

# 统计差异
differences = []
merged_data = []

for url in sorted(all_urls):
    song_ids_1 = url_dict1.get(url, set())
    song_ids_2 = url_dict2.get(url, set())

    # 合并所有 song_ids (去重)
    all_song_ids = sorted(song_ids_1 | song_ids_2)

    merged_data.append({
        "url": url,
        "song_ids": all_song_ids
    })

    # 如果两边的 song_ids 不同,记录差异
    if song_ids_1 != song_ids_2:
        only_in_first = song_ids_1 - song_ids_2
        only_in_second = song_ids_2 - song_ids_1

        differences.append({
            "url": url,
            "第一个JSON的song_ids数量": len(song_ids_1),
            "第二个JSON的song_ids数量": len(song_ids_2),
            "合并后总数": len(all_song_ids),
            "只在第一个JSON": list(only_in_first),
            "只在第二个JSON": list(only_in_second),
            "共同拥有": list(song_ids_1 & song_ids_2)
        })

# 保存合并后的完整数据
with open('merged_results.json', 'w', encoding='utf-8') as f:
    json.dump(merged_data, f, ensure_ascii=False, indent=2)

# 保存差异报告
with open('song_ids_差异报告.json', 'w', encoding='utf-8') as f:
    json.dump(differences, f, ensure_ascii=False, indent=2)

# 打印统计信息
print(f"总链接数: {len(all_urls)}")
print(f"有 song_ids 差异的链接数: {len(differences)}")
print(f"song_ids 完全相同的链接数: {len(all_urls) - len(differences)}")

# 统计合并后的总 song_ids 数
total_merged_song_ids = sum(len(item['song_ids']) for item in merged_data)
print(f"\n合并后总 song_ids 数: {total_merged_song_ids}")

# 打印前几个有差异的链接
if differences:
    print("\n" + "=" * 50)
    print("前 5 个有差异的链接示例:")
    print("=" * 50)
    for diff in differences[:5]:
        print(f"\nURL: {diff['url']}")
        print(f"  第一个JSON: {diff['第一个JSON的song_ids数量']} 个")
        print(f"  第二个JSON: {diff['第二个JSON的song_ids数量']} 个")
        print(f"  合并后: {diff['合并后总数']} 个")
        if diff['只在第一个JSON']:
            print(f"  只在第一个: {diff['只在第一个JSON']}")
        if diff['只在第二个JSON']:
            print(f"  只在第二个: {diff['只在第二个JSON']}")

print("\n" + "=" * 50)
print("文件已生成:")
print("  - merged_results.json (合并后的完整数据)")
print("  - song_ids_差异报告.json (详细差异报告)")
print("=" * 50)