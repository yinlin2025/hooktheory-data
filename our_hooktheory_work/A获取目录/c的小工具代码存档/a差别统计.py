import json

# 读取第一个 JSON 文件
with open('merged_results旧.json', 'r', encoding='utf-8') as f:
    data1 = json.load(f)

# 读取第二个 JSON 文件
with open('第三次.json', 'r', encoding='utf-8') as f:
    data2 = json.load(f)

# 提取所有 song_ids
song_ids_1 = set()
for item in data1:
    song_ids_1.update(item['song_ids'])

song_ids_2 = set()
for item in data2:
    song_ids_2.update(item['song_ids'])

# 统计
only_in_first = song_ids_1 - song_ids_2  # 只在第一个文件中
only_in_second = song_ids_2 - song_ids_1  # 只在第二个文件中
in_both = song_ids_1 & song_ids_2  # 两个文件都有

print(f"第一个 JSON 文件总 song_ids 数: {len(song_ids_1)}")
print(f"第二个 JSON 文件总 song_ids 数: {len(song_ids_2)}")
print(f"\n只在第一个 JSON 中的 song_ids 数量: {len(only_in_first)}")
print(f"只在第二个 JSON 中的 song_ids 数量: {len(only_in_second)}")
print(f"两个 JSON 都有的 song_ids 数量: {len(in_both)}")

# 打印详细信息
print("\n" + "="*50)
print("只在第一个 JSON 中的 song_ids:")
print("="*50)
for song_id in sorted(only_in_first):
    print(song_id)

print("\n" + "="*50)
print("只在第二个 JSON 中的 song_ids:")
print("="*50)
for song_id in sorted(only_in_second):
    print(song_id)

# 保存结果到文件
result = {
    "只在第一个JSON中": list(only_in_first),
    "只在第二个JSON中": list(only_in_second),
    "两个JSON都有": list(in_both),
    "统计": {
        "第一个JSON总数": len(song_ids_1),
        "第二个JSON总数": len(song_ids_2),
        "只在第一个": len(only_in_first),
        "只在第二个": len(only_in_second),
        "共同拥有": len(in_both)
    }
}

with open('song_ids_对比结果.json', 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print("\n结果已保存到 'song_ids_对比结果.json'")