import json
import xml.etree.ElementTree as ET
import os
import re
from typing import Optional, List, Dict, Tuple


class MusicConverter:
    """JSON1 (XML格式) 转 JSON2 的通用转换器"""

    KEY_TO_PITCH_CLASS = {
        'C': 0, 'C#': 1, 'Db': 1,
        'D': 2, 'D#': 3, 'Eb': 3,
        'E': 4, 'Fb': 4,
        'F': 5, 'E#': 5, 'F#': 6, 'Gb': 6,
        'G': 7, 'G#': 8, 'Ab': 8,
        'A': 9, 'A#': 10, 'Bb': 10,
        'B': 11, 'Cb': 11
    }

    MAJOR_SCALE_INTERVALS = {1: 0, 2: 2, 3: 4, 4: 5, 5: 7, 6: 9, 7: 11}
    MINOR_SCALE_INTERVALS = {1: 0, 2: 2, 3: 3, 4: 5, 5: 7, 6: 8, 7: 10}

    MAJOR_CHORD_TYPES = {
        1: 'major', 2: 'minor', 3: 'minor',
        4: 'major', 5: 'major', 6: 'minor', 7: 'diminished'
    }

    MINOR_CHORD_TYPES = {
        1: 'minor', 2: 'diminished', 3: 'major',
        4: 'minor', 5: 'minor', 6: 'major', 7: 'major'
    }

    CHORD_INTERVALS = {
        'major': [4, 3],
        'minor': [3, 4],
        'diminished': [3, 3],
        'augmented': [4, 4],
        'sus2': [2, 5],
        'sus4': [5, 2],
    }

    def __init__(self, json1_data: Dict, song_id: str = None):
        """
        初始化转换器

        Args:
            json1_data: JSON1格式的数据
            song_id: 歌曲ID，如 "dJNgq_B-orz"
        """
        self.json1_data = json1_data
        self.song_id = song_id
        self.xml_root = None
        self.meta = None
        self.tonic_pitch_class = 0
        self.is_minor = False
        self.beats_in_measure = 4
        self.bpm = 120.0

    def parse(self) -> Dict:
        self.xml_root = ET.fromstring(self.json1_data['xmlData'])
        self.meta = self.xml_root.find('meta')

        artist = self._get_text('artist', 'Unknown Artist')
        title = self._get_text('title', 'Unknown Title')
        self.bpm = self._get_float('BPM', 120.0)
        key = self._get_text('key', 'C')
        youtube_id = self._get_text('YouTubeID', '')
        self.beats_in_measure = self._get_int('beats_in_measure', 4)

        self.tonic_pitch_class, self.is_minor = self._parse_key(key)
        all_notes, all_chords, total_beats = self._collect_all_data()
        global_start = self._get_global_start()
        alignment = self._generate_alignment(total_beats, global_start)

        # 使用传入的 song_id，如果没有则生成一个
        unique_id = self.song_id if self.song_id else self._generate_fallback_id(artist, title)

        return self._build_output(
            unique_id, artist, title, youtube_id,
            total_beats, alignment, all_notes, all_chords
        )

    def _get_text(self, tag: str, default: str = '') -> str:
        elem = self.meta.find(tag)
        return elem.text if elem is not None and elem.text else default

    def _get_float(self, tag: str, default: float = 0.0) -> float:
        try:
            return float(self._get_text(tag, str(default)))
        except ValueError:
            return default

    def _get_int(self, tag: str, default: int = 0) -> int:
        try:
            return int(self._get_text(tag, str(default)))
        except ValueError:
            return default

    def _parse_key(self, key: str) -> Tuple[int, bool]:
        key = key.strip()
        is_minor = False

        if 'm' in key.lower() and 'maj' not in key.lower():
            is_minor = True
            key = key.replace('minor', '').replace('Minor', '')
            key = key.replace('m', '').replace('M', '')

        key = key.replace('major', '').replace('Major', '').strip()
        pitch_class = self.KEY_TO_PITCH_CLASS.get(key, 0)

        return pitch_class, is_minor

    def _scale_degree_to_pitch_class(self, scale_degree: str) -> Optional[int]:
        """将音级转换为pitch_class"""
        if scale_degree is None or scale_degree == 'rest':
            return None

        degree_str = str(scale_degree).strip()
        modifier = 0

        if 'f' in degree_str or 'b' in degree_str:
            modifier = -1
            degree_str = degree_str.replace('f', '').replace('b', '')
        elif 's' in degree_str or '#' in degree_str:
            modifier = 1
            degree_str = degree_str.replace('s', '').replace('#', '')

        try:
            degree = int(degree_str)
        except ValueError:
            return None

        scale = self.MINOR_SCALE_INTERVALS if self.is_minor else self.MAJOR_SCALE_INTERVALS
        interval = scale.get(degree, 0) + modifier
        pitch_class = (self.tonic_pitch_class + interval) % 12

        return pitch_class

    def _adjust_octave(self, original_octave: int, pitch_class: int) -> int:
        """
        根据pitch_class调整八度

        规则：当 pitch_class < tonic_pitch_class 时，octave + 1
        """
        if pitch_class < self.tonic_pitch_class:
            return original_octave + 1
        return original_octave

    def _parse_chord(self, chord_elem, beat_offset: float) -> Optional[Dict]:
        is_rest = self._safe_int(chord_elem.find('isRest'), 0)
        if is_rest == 1:
            return None

        start_beat_abs = self._safe_float(chord_elem.find('start_beat_abs'), 0)
        chord_duration = self._safe_float(chord_elem.find('chord_duration'), 4)

        sd = self._safe_text(chord_elem.find('sd'))
        fb = self._safe_text(chord_elem.find('fb'))
        sus = self._safe_text(chord_elem.find('sus'))
        borrowed = self._safe_text(chord_elem.find('borrowed'))
        sec = self._safe_text(chord_elem.find('sec'))

        if not sd:
            return None

        try:
            sd_int = int(sd)
        except ValueError:
            return None

        root_pc = self._scale_degree_to_pitch_class(sd)
        if root_pc is None:
            return None

        chord_type = self._determine_chord_type(sd_int, borrowed, sus, sec)
        intervals = list(self.CHORD_INTERVALS.get(chord_type, [4, 3]))
        intervals = self._add_seventh(intervals, chord_type, sd_int, fb)
        inversion = self._get_inversion(fb)

        return {
            'onset': beat_offset + start_beat_abs,
            'offset': beat_offset + start_beat_abs + chord_duration,
            'root_pitch_class': root_pc,
            'root_position_intervals': intervals,
            'inversion': inversion
        }

    def _determine_chord_type(self, sd: int, borrowed: str, sus: str, sec: str) -> str:
        if sus == '2':
            return 'sus2'
        elif sus == '4':
            return 'sus4'

        chord_types = self.MINOR_CHORD_TYPES if self.is_minor else self.MAJOR_CHORD_TYPES
        chord_type = chord_types.get(sd, 'major')

        if borrowed == 'b':
            if chord_type == 'major':
                chord_type = 'minor'
            elif chord_type == 'minor':
                chord_type = 'major'

        return chord_type

    def _add_seventh(self, intervals: List[int], chord_type: str, sd: int, fb: str) -> List[int]:
        if fb == '7':
            if chord_type == 'major':
                if sd in [1, 4]:
                    intervals.append(4)
                else:
                    intervals.append(3)
            elif chord_type == 'minor':
                intervals.append(3)
            elif chord_type == 'diminished':
                intervals.append(3)
        return intervals

    def _get_inversion(self, fb: str) -> int:
        if fb == '6':
            return 1
        elif fb == '64':
            return 2
        elif fb == '65':
            return 1
        elif fb == '43':
            return 2
        elif fb == '42' or fb == '2':
            return 3
        return 0

    def _parse_note(self, note_elem, beat_offset: float) -> Optional[Dict]:
        is_rest = self._safe_int(note_elem.find('isRest'), 0)
        if is_rest == 1:
            return None

        start_beat_abs = self._safe_float(note_elem.find('start_beat_abs'), 0)
        note_length = self._safe_float(note_elem.find('note_length'), 1)
        scale_degree = self._safe_text(note_elem.find('scale_degree'))
        octave = self._safe_int(note_elem.find('octave'), 0)

        pitch_class = self._scale_degree_to_pitch_class(scale_degree)
        if pitch_class is None:
            return None

        # 应用八度调整规则
        adjusted_octave = self._adjust_octave(octave, pitch_class)

        return {
            'onset': beat_offset + start_beat_abs,
            'offset': beat_offset + start_beat_abs + note_length,
            'octave': adjusted_octave,
            'pitch_class': pitch_class
        }

    def _collect_all_data(self) -> Tuple[List[Dict], List[Dict], int]:
        all_notes = []
        all_chords = []
        beat_offset = 0

        sections = self.xml_root.find('sections')
        if sections is None:
            return all_notes, all_chords, 0

        for section in sections:
            for segment in section.findall('segment'):
                num_measures = self._safe_int(segment.find('numMeasures'), 0)

                notes_elem = segment.find('notes')
                if notes_elem is not None:
                    for note_elem in notes_elem.findall('note'):
                        note = self._parse_note(note_elem, beat_offset)
                        if note:
                            all_notes.append(note)

                chords_elem = segment.find('chords')
                if chords_elem is not None:
                    for chord_elem in chords_elem.findall('chord'):
                        chord = self._parse_chord(chord_elem, beat_offset)
                        if chord:
                            all_chords.append(chord)

                beat_offset += num_measures * self.beats_in_measure

        return all_notes, all_chords, beat_offset

    def _get_global_start(self) -> float:
        sections_meta = self.meta.find('sections')
        if sections_meta is not None:
            for section in sections_meta:
                global_start_elem = section.find('global_start')
                if global_start_elem is not None and global_start_elem.text:
                    try:
                        return float(global_start_elem.text)
                    except ValueError:
                        pass
        return 0.0

    def _generate_alignment(self, total_beats: int, global_start: float) -> Dict:
        beat_duration = 60.0 / self.bpm

        refined_beats = list(range(total_beats + 1))
        refined_times = [round(global_start + i * beat_duration, 4) for i in refined_beats]

        return {
            'swing': 'STRAIGHT',
            'user': {
                'beats': [0, total_beats],
                'times': [refined_times[0], refined_times[-1]]
            },
            'refined': {
                'beats': refined_beats,
                'times': refined_times
            }
        }

    def _generate_fallback_id(self, artist: str, title: str) -> str:
        """当没有提供ID时，生成备用ID"""
        import hashlib
        source = f"{artist}-{title}-{self.json1_data.get('ID', '')}"
        return hashlib.md5(source.encode()).hexdigest()[:11]

    def _build_output(self, unique_id: str, artist: str, title: str,
                      youtube_id: str, total_beats: int, alignment: Dict,
                      all_notes: List, all_chords: List) -> Dict:

        artist_slug = artist.lower().replace(' ', '-')
        title_slug = title.lower().replace(' ', '-')

        scale_intervals = [2, 1, 2, 2, 1, 2] if self.is_minor else [2, 2, 1, 2, 2, 2]

        tags = ["NO_SWING", "MELODY", "HARMONY"]
        if youtube_id:
            tags.insert(1, "AUDIO_AVAILABLE")

        return {
            unique_id: {
                "tags": tags,
                "split": "TRAIN",
                "hooktheory": {
                    "id": unique_id,
                    "artist": artist_slug,
                    "song": title_slug,
                    "annotators": ["Hooktheory"],
                    "urls": {
                        "artist": f"https://www.hooktheory.com/theorytab/artists/{artist[0].lower()}/{artist_slug}",
                        "song": f"https://www.hooktheory.com/theorytab/view/{artist_slug}/{title_slug}",
                        "clip": f"https://hookpad.hooktheory.com/?idOfSong={unique_id}"
                    }
                },
                "youtube": {
                    "id": youtube_id,
                    "url": f"https://www.youtube.com/watch?v={youtube_id}" if youtube_id else "",
                    "duration": None
                },
                "alignment": alignment,
                "annotations": {
                    "num_beats": total_beats,
                    "meters": [{
                        "beat": 0,
                        "beats_per_bar": self.beats_in_measure,
                        "beat_unit": 4
                    }],
                    "keys": [{
                        "beat": 0,
                        "tonic_pitch_class": self.tonic_pitch_class,
                        "scale_degree_intervals": scale_intervals
                    }],
                    "melody": all_notes,
                    "harmony": all_chords
                }
            }
        }

    @staticmethod
    def _safe_text(elem) -> str:
        return elem.text.strip() if elem is not None and elem.text else ''

    @staticmethod
    def _safe_float(elem, default: float = 0.0) -> float:
        try:
            return float(elem.text) if elem is not None and elem.text else default
        except ValueError:
            return default

    @staticmethod
    def _safe_int(elem, default: int = 0) -> int:
        try:
            return int(elem.text) if elem is not None and elem.text else default
        except ValueError:
            return default


def extract_song_id_from_filename(filename: str) -> str:
    """
    从文件名中提取歌曲ID

    例如：
    - "dJNgq_B-orz(the-way-i-am@).json" -> "dJNgq_B-orz"
    - "abc123(song-name).json" -> "abc123"
    - "xyz_456.json" -> "xyz_456"
    """
    # 获取不带路径的文件名
    basename = os.path.basename(filename)

    # 去掉扩展名
    name_without_ext = os.path.splitext(basename)[0]

    # 尝试提取括号前的部分
    match = re.match(r'^([^(]+)', name_without_ext)
    if match:
        return match.group(1).strip()

    return name_without_ext


def convert_json1_to_json2(json1_data: Dict, song_id: str = None) -> Dict:
    """
    便捷函数：将JSON1格式转换为JSON2格式

    Args:
        json1_data: JSON1格式的数据
        song_id: 歌曲ID，如 "dJNgq_B-orz"
    """
    converter = MusicConverter(json1_data, song_id)
    return converter.parse()


def convert_file(input_file: str, output_file: str = None) -> Dict:
    """
    转换单个文件

    Args:
        input_file: 输入文件路径，如 "dJNgq_B-orz(the-way-i-am@).json"
        output_file: 输出文件路径（可选）

    Returns:
        转换后的JSON2数据
    """
    # 从文件名提取ID
    song_id = extract_song_id_from_filename(input_file)
    print(f"提取的歌曲ID: {song_id}")

    # 读取输入文件
    with open(input_file, 'r', encoding='utf-8') as f:
        json1_data = json.load(f)

    # 转换
    json2_data = convert_json1_to_json2(json1_data, song_id)

    # 保存输出文件
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(json2_data, f, indent=2, ensure_ascii=False)
        print(f"已保存到: {output_file}")

    return json2_data


# ==================== 主程序 ====================
if __name__ == '__main__':
    import sys

    # 默认输入文件
    INPUT_FILE = 'dJNgq_B-orz(the-way-i-am@).json'

    # 支持命令行参数
    if len(sys.argv) > 1:
        INPUT_FILE = sys.argv[1]

    # 生成输出文件名
    song_id = extract_song_id_from_filename(INPUT_FILE)
    OUTPUT_FILE = f'{song_id}_converted.json'

    print(f"输入文件: {INPUT_FILE}")
    print(f"输出文件: {OUTPUT_FILE}")
    print("-" * 50)

    try:
        json2_data = convert_file(INPUT_FILE, OUTPUT_FILE)

        # 验证结果
        key = list(json2_data.keys())[0]
        print(f"\n验证:")
        print(f"  ID: {key}")
        print(f"  Tonic: {json2_data[key]['annotations']['keys'][0]['tonic_pitch_class']}")
        print(f"  总拍数: {json2_data[key]['annotations']['num_beats']}")
        print(f"  旋律音符数: {len(json2_data[key]['annotations']['melody'])}")
        print(f"  和弦数: {len(json2_data[key]['annotations']['harmony'])}")

    except FileNotFoundError:
        print(f"错误: 文件不存在 - {INPUT_FILE}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)
