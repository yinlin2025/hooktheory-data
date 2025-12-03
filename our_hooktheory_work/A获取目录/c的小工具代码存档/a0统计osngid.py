import json

# 读取 JSON 文件
with open('results.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# 统计 song_ids 的总数
total_song_ids = sum(len(item['song_ids']) for item in data)

print(total_song_ids)
with open('第二次.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# 统计 song_ids 的总数
total_song_ids = sum(len(item['song_ids']) for item in data)

print(total_song_ids)