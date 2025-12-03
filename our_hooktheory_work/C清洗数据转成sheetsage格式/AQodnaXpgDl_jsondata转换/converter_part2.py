#!/usr/bin/env python3
"""
Hooktheory JSON 转换器 - 第二部分：转换类和主程序
"""

from converter_part1 import *


# ============================================================================
# 转换类
# ============================================================================

class HooktheoryConverter:
    def __init__(self, song_id: str = None, artist: str = "unknown"):
        self.song_id = song_id
        self.artist = artist
        self.tonic_pitch = 0
        self.scale = 'major'
        self.keys = []

    def convert(self, raw_json: Dict) -> Dict:
        if 'jsonData' in raw_json and isinstance(raw_json['jsonData'], str):
            inner_data = json.loads(raw_json['jsonData'])
        elif 'jsonData' in raw_json and isinstance(raw_json['jsonData'], dict):
            inner_data = raw_json['jsonData']
        else:
            inner_data = raw_json

        song_name = raw_json.get('song', inner_data.get('song', 'Unknown'))
        raw_id = raw_json.get('ID', inner_data.get('ID', 'unknown'))
        song_id = self.song_id or f"converted_{raw_id}"

        self.keys = inner_data.get('keys', [])
        meters = inner_data.get('meters', [])
        chords = inner_data.get('chords', [])
        notes = inner_data.get('notes', [])
        youtube_info = inner_data.get('youtube', {})

        if self.keys:
            first_key = self.keys[0]
            self.tonic_pitch = NOTE_TO_PITCH_CLASS.get(first_key.get('tonic', 'C'), 0)
            self.scale = first_key.get('scale', 'major')

        converted_keys = self._convert_keys(self.keys)
        converted_meters = self._convert_meters(meters)
        converted_melody = self._convert_melody(notes)
        converted_harmony = self._convert_harmony(chords)
        num_beats = self._calculate_num_beats(converted_melody, converted_harmony)

        yt_id = youtube_info.get('id', '')
        if yt_id and 'youtube.com' in str(yt_id):
            if 'v=' in yt_id:
                yt_id = yt_id.split('v=')[-1].split('&')[0]

        result = {
            song_id: {
                "tags": self._generate_tags(converted_melody, converted_harmony),
                "split": "VALID",
                "hooktheory": {
                    "id": song_id,
                    "artist": self.artist,
                    "song": song_name.lower().replace(' ', '-').replace("'", ""),
                    "annotators": [],
                    "urls": {
                        "artist": "",
                        "song": "",
                        "clip": f"https://hookpad.hooktheory.com/?idOfSong={song_id}"
                    }
                },
                "youtube": {
                    "id": yt_id if yt_id else "(后面Youtube给)",
                    "url": f"https://www.youtube.com/watch?v={yt_id}" if yt_id else "(后面Youtube给)",
                    "duration": 0
                },
                "alignment": {
                    "swing": "STRAIGHT",
                    "user": {
                        "beats": [0, num_beats],
                        "times": ["(后面Youtube给)", "(后面Youtube给)"]
                    },
                    "refined": {
                        "beats": list(range(num_beats + 1)),
                        "times": ["(后面Youtube给)"] * (num_beats + 1)
                    }
                },
                "annotations": {
                    "num_beats": num_beats,
                    "meters": converted_meters,
                    "keys": converted_keys,
                    "melody": converted_melody,
                    "harmony": converted_harmony
                }
            }
        }
        return result

    def _get_key_at_beat(self, beat: float) -> Tuple[int, str]:
        tonic_pitch = self.tonic_pitch
        scale = self.scale
        for key in self.keys:
            key_beat = key.get('beat', 1) - 1
            if key_beat <= beat:
                tonic_pitch = NOTE_TO_PITCH_CLASS.get(key.get('tonic', 'C'), 0)
                scale = key.get('scale', 'major')
        return tonic_pitch, scale

    def _convert_keys(self, keys: List[Dict]) -> List[Dict]:
        result = []
        for key in keys:
            tonic = key.get('tonic', 'C')
            scale = key.get('scale', 'major')
            beat = key.get('beat', 1) - 1
            tonic_pitch = NOTE_TO_PITCH_CLASS.get(tonic, 0)
            intervals = SCALE_INTERVALS.get(scale, SCALE_INTERVALS['major'])[:-1]
            result.append({
                "beat": beat,
                "tonic_pitch_class": tonic_pitch,
                "scale_degree_intervals": intervals
            })
        return result

    def _convert_meters(self, meters: List[Dict]) -> List[Dict]:
        result = []
        for meter in meters:
            beat = meter.get('beat', 1) - 1
            num_beats = meter.get('numBeats', 4)
            beat_unit = meter.get('beatUnit', 1)
            unit_map = {1: 4, 2: 2, 0.5: 8, 0.25: 16}
            unit = unit_map.get(beat_unit, 4)
            result.append({
                "beat": beat,
                "beats_per_bar": num_beats,
                "beat_unit": unit
            })
        return result

    def _convert_melody(self, notes: List[Dict]) -> List[Dict]:
        result = []
        for note in notes:
            if note.get('isRest', False):
                continue
            sd = note.get('sd', '1')
            octave = note.get('octave', 0)
            beat = note.get('beat', 1) - 1
            duration = note.get('duration', 1)
            tonic_pitch, scale = self._get_key_at_beat(beat)
            pitch_class = sd_to_pitch_class(str(sd), tonic_pitch, scale)
            result.append({
                "onset": beat,
                "offset": beat + duration,
                "octave": octave,
                "pitch_class": pitch_class
            })
        result.sort(key=lambda x: (x['onset'], x['pitch_class']))
        return result

    def _convert_harmony(self, chords: List[Dict]) -> List[Dict]:
        result = []
        sorted_chords = sorted(chords, key=lambda x: x.get('beat', 1))

        for i, chord in enumerate(sorted_chords):
            if chord.get('isRest', False):
                continue

            beat = chord.get('beat', 1) - 1
            root = chord.get('root', 1)
            chord_type = chord.get('type', 5)
            inversion = chord.get('inversion', 0)
            alterations = chord.get('alterations', [])
            suspensions = chord.get('suspensions', [])
            omits = chord.get('omits', [])
            adds = chord.get('adds', [])
            borrowed = chord.get('borrowed', '')

            if i + 1 < len(sorted_chords):
                next_beat = sorted_chords[i + 1].get('beat', 1) - 1
                duration = next_beat - beat
            else:
                duration = chord.get('duration', 1)
            if duration <= 0:
                duration = chord.get('duration', 1)

            tonic_pitch, scale = self._get_key_at_beat(beat)
            root_pitch = root_to_pitch_class(root, tonic_pitch, scale, borrowed)
            intervals = get_chord_intervals(
                root, chord_type, tonic_pitch, scale,
                inversion, alterations, suspensions, omits, adds, borrowed
            )

            result.append({
                "onset": beat,
                "offset": beat + duration,
                "root_pitch_class": root_pitch,
                "root_position_intervals": intervals,
                "inversion": inversion
            })

        result.sort(key=lambda x: x['onset'])
        return result

    def _calculate_num_beats(self, melody: List[Dict], harmony: List[Dict]) -> int:
        max_beat = 0
        for note in melody:
            max_beat = max(max_beat, note.get('offset', 0))
        for chord in harmony:
            max_beat = max(max_beat, chord.get('offset', 0))
        return int(max_beat)

    def _generate_tags(self, melody: List[Dict], harmony: List[Dict]) -> List[str]:
        tags = ["NO_SWING"]
        if melody:
            tags.append("MELODY")
        if harmony:
            tags.append("HARMONY")
        return tags


# ============================================================================
# 主程序
# ============================================================================

if __name__ == '__main__':
    INPUT_FILE = "来源于网站.json"
    OUTPUT_FILE = "converted_output.json"

    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        raw_data = json.load(f)

    converter = HooktheoryConverter(song_id="AaoGwaWBoeQ", artist="joji")
    result = converter.convert(raw_data)

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
