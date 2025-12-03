import json
from pathlib import Path


def convert_lead_sheet(input_file, output_file):
    """将copy.json格式转换为目标格式"""

    # 读取原始数据
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # ===== 辅助映射表 =====

    # 音名到pitch_class映射
    tonic_to_pitch_class = {
        'C': 0, 'C#': 1, 'Db': 1,
        'D': 2, 'D#': 3, 'Eb': 3,
        'E': 4, 'Fb': 4,
        'F': 5, 'E#': 5, 'F#': 6, 'Gb': 6,
        'G': 7, 'G#': 8, 'Ab': 8,
        'A': 9, 'A#': 10, 'Bb': 10,
        'B': 11, 'Cb': 11
    }

    # 大调音级到半音偏移
    major_sd_to_semitone = {
        '1': 0, '#1': 1, 'b2': 1,
        '2': 2, '#2': 3, 'b3': 3,
        '3': 4,
        '4': 5, '#4': 6, 'b5': 6,
        '5': 7, '#5': 8, 'b6': 8,
        '6': 9, '#6': 10, 'b7': 10,
        '7': 11
    }

    # 小调音级到半音偏移 (自然小调)
    minor_sd_to_semitone = {
        '1': 0, '#1': 1, 'b2': 1,
        '2': 2,
        '3': 3, '#3': 4, 'b4': 4,
        '4': 5, '#4': 6, 'b5': 6,
        '5': 7, '#5': 8, 'b6': 8,
        '6': 8, '#6': 9,
        '7': 10, '#7': 11,
        'b7': 10
    }

    # 调式音程模式
    scale_intervals = {
        'major': [2, 2, 1, 2, 2, 2],  # 大调: 全全半全全全(半)
        'minor': [2, 1, 2, 2, 1, 2],  # 自然小调: 全半全全半全(全)
        'harmonicMinor': [2, 1, 2, 2, 1, 3],  # 和声小调
        'dorian': [2, 1, 2, 2, 2, 1],  # 多里安
    }

    # 和弦类型到音程
    def get_chord_intervals(chord):
        """根据和弦信息计算root_position_intervals"""
        chord_type = chord.get('type', 5)
        borrowed = chord.get('borrowed', '')
        root = chord.get('root', 1)

        # 基本三和弦类型
        if chord_type == 5:  # 三和弦
            # 根据借用和弦和音级判断大小
            if borrowed in ['minor', 'harmonicMinor', 'dorian']:
                return [3, 4]  # 小三和弦
            elif borrowed == 'major':
                return [4, 3]  # 大三和弦
            else:
                # 默认根据音级判断（小调中）
                if root in [1, 4, 5]:
                    return [3, 4]  # 小三和弦
                elif root in [3, 6, 7]:
                    return [4, 3]  # 大三和弦
                elif root == 2:
                    return [3, 3]  # 减三和弦
                else:
                    return [4, 3]

        elif chord_type == 7:  # 七和弦
            if borrowed in ['minor', 'harmonicMinor']:
                return [3, 4, 3]  # 小七和弦
            else:
                return [4, 3, 3]  # 属七和弦

        elif chord_type == 11:  # 十一和弦
            return [4, 3, 3, 4]  # 简化处理

        else:
            return [4, 3]  # 默认大三和弦

    # ===== 获取调性信息 =====

    def get_key_at_beat(beat, keys):
        """获取指定拍位的调性"""
        current_key = keys[0]
        for key in keys:
            if key['beat'] <= beat:
                current_key = key
            else:
                break
        return current_key

    # ===== 转换旋律 =====

    def convert_melody(notes, keys):
        """转换旋律音符"""
        melody = []

        for note in notes:
            if note.get('isRest', False):
                continue

            # 获取当前调性
            current_key = get_key_at_beat(note['beat'], keys)
            tonic = current_key['tonic']
            scale = current_key['scale']

            # 获取音级
            sd = note['sd']
            octave = note['octave']

            # 选择音级映射
            if scale == 'major':
                sd_map = major_sd_to_semitone
            else:
                sd_map = minor_sd_to_semitone

            # 计算pitch_class
            tonic_pc = tonic_to_pitch_class.get(tonic, 0)
            sd_semitone = sd_map.get(sd, 0)
            pitch_class = (tonic_pc + sd_semitone) % 12

            # 计算onset和offset (beat从1开始，转换为从0开始)
            onset = note['beat'] - 1
            offset = onset + note['duration']

            melody.append({
                'onset': onset,
                'offset': offset,
                'octave': octave,
                'pitch_class': pitch_class
            })

        return melody

    # ===== 转换和弦 =====

    def convert_harmony(chords, keys):
        """转换和弦"""
        harmony = []

        for chord in chords:
            if chord.get('isRest', False):
                continue

            # 获取当前调性
            current_key = get_key_at_beat(chord['beat'], keys)
            tonic = current_key['tonic']

            # 计算root_pitch_class
            root = chord['root']
            tonic_pc = tonic_to_pitch_class.get(tonic, 0)

            # 根音音级到半音偏移 (1=0, 2=2, 3=4, 4=5, 5=7, 6=9, 7=11 for major)
            root_semitones = {1: 0, 2: 2, 3: 4, 4: 5, 5: 7, 6: 9, 7: 8}  # 小调中6级是8
            root_semitone = root_semitones.get(root, 0)
            root_pitch_class = (tonic_pc + root_semitone) % 12

            # 计算音程
            intervals = get_chord_intervals(chord)

            # 计算onset和offset
            onset = chord['beat'] - 1
            offset = onset + chord['duration']

            harmony.append({
                'onset': onset,
                'offset': offset,
                'root_pitch_class': root_pitch_class,
                'root_position_intervals': intervals,
                'inversion': chord.get('inversion', 0)
            })

        return harmony

    # ===== 转换调性 =====

    def convert_keys(keys):
        """转换调性信息"""
        converted_keys = []

        for key in keys:
            tonic = key['tonic']
            scale = key['scale']

            tonic_pc = tonic_to_pitch_class.get(tonic, 0)
            intervals = scale_intervals.get(scale, scale_intervals['minor'])

            converted_keys.append({
                'beat': key['beat'] - 1,  # 从0开始
                'tonic_pitch_class': tonic_pc,
                'scale_degree_intervals': intervals
            })

        return converted_keys

    # ===== 计算总拍数 =====

    def calculate_num_beats(notes, chords):
        """计算总拍数"""
        max_beat = 0

        for note in notes:
            end_beat = note['beat'] + note['duration']
            max_beat = max(max_beat, end_beat)

        for chord in chords:
            end_beat = chord['beat'] + chord['duration']
            max_beat = max(max_beat, end_beat)

        return int(max_beat) - 1  # 转换为从0开始

    # ===== 执行转换 =====

    # 提取原始数据
    notes = data.get('notes', [])
    chords = data.get('chords', [])
    keys = data.get('keys', [])
    fp = data.get('fp', 'unknown')

    # 转换各部分
    melody = convert_melody(notes, keys)
    harmony = convert_harmony(chords, keys)
    converted_keys = convert_keys(keys)
    num_beats = calculate_num_beats(notes, chords)

    # 构建目标格式
    song_id = fp[:11] if len(fp) >= 11 else fp  # 使用fingerprint作为ID

    result = {
        song_id: {
            "tags": [
                "NO_SWING",
                "MELODY",
                "HARMONY"
            ],
            "split": "VALID",
            "hooktheory": {
                "id": song_id,
                "artist": "",  # 后面再填
                "song": "",  # 后面再填
                "annotators": [],
                "urls": {
                    "artist": "",
                    "song": "",
                    "clip": ""
                }
            },
            "youtube": {
                "id": "",  # 后面再填
                "url": "",  # 后面再填
                "duration": 0  # 后面再填
            },
            "alignment": {
                "swing": "STRAIGHT",
                "user": {
                    "beats": [],  # 后面再填
                    "times": []  # 后面再填
                },
                "refined": {
                    "beats": list(range(num_beats + 1)),
                    "times": []  # 后面再填
                }
            },
            "annotations": {
                "num_beats": num_beats,
                "meters": [
                    {
                        "beat": 0,
                        "beats_per_bar": 4,  # 默认4/4拍
                        "beat_unit": 4
                    }
                ],
                "keys": converted_keys,
                "melody": melody,
                "harmony": harmony
            }
        }
    }

    # 保存结果
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"✅ 转换完成!")
    print(f"📊 统计信息:")
    print(f"  🎵 旋律音符: {len(melody)}")
    print(f"  🎹 和弦数量: {len(harmony)}")
    print(f"  🎼 调性数量: {len(converted_keys)}")
    print(f"  ⏱️ 总拍数: {num_beats}")
    print(f"  💾 保存到: {output_file}")

    return result


# 执行转换
if __name__ == "__main__":
    result = convert_lead_sheet("copy.json", "converted_lead_sheet.json")

    # 打印预览
    print("\n📋 预览结果:")
    print(json.dumps(result, indent=2, ensure_ascii=False)[:2000] + "...")
