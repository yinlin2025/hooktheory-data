#!/usr/bin/env python3
"""
Hooktheory JSON 转换器 - 第一部分：工具函数
"""

import json
from typing import Dict, List, Tuple

# ============================================================================
# 常量定义
# ============================================================================

NOTE_TO_PITCH_CLASS = {
    'C': 0, 'C#': 1, 'Db': 1,
    'D': 2, 'D#': 3, 'Eb': 3,
    'E': 4, 'Fb': 4, 'E#': 5,
    'F': 5, 'F#': 6, 'Gb': 6,
    'G': 7, 'G#': 8, 'Ab': 8,
    'A': 9, 'A#': 10, 'Bb': 10,
    'B': 11, 'Cb': 11, 'B#': 0
}

SCALE_INTERVALS = {
    'major': [2, 2, 1, 2, 2, 2, 1],
    'minor': [2, 1, 2, 2, 1, 2, 2],
    'natural_minor': [2, 1, 2, 2, 1, 2, 2],
    'aeolian': [2, 1, 2, 2, 1, 2, 2],
    'dorian': [2, 1, 2, 2, 2, 1, 2],
    'phrygian': [1, 2, 2, 2, 1, 2, 2],
    'lydian': [2, 2, 2, 1, 2, 2, 1],
    'mixolydian': [2, 2, 1, 2, 2, 1, 2],
    'locrian': [1, 2, 2, 1, 2, 2, 2],
    'harmonicMinor': [2, 1, 2, 2, 1, 3, 1],
    'harmonic_minor': [2, 1, 2, 2, 1, 3, 1],
    'melodicMinor': [2, 1, 2, 2, 2, 2, 1],
    'melodic_minor': [2, 1, 2, 2, 2, 2, 1],
}


# ============================================================================
# 工具函数
# ============================================================================

def get_scale_pitches(tonic_pitch: int, scale: str) -> List[int]:
    intervals = SCALE_INTERVALS.get(scale, SCALE_INTERVALS['major'])
    pitches = [tonic_pitch]
    current = tonic_pitch
    for i in range(6):
        current = (current + intervals[i]) % 12
        pitches.append(current)
    return pitches


def sd_to_pitch_class(sd: str, tonic_pitch: int, scale: str) -> int:
    scale_pitches = get_scale_pitches(tonic_pitch, scale)
    modifier = 0
    sd_clean = str(sd)
    if sd_clean.startswith('b'):
        modifier = -1
        sd_clean = sd_clean[1:]
    elif sd_clean.startswith('#'):
        modifier = 1
        sd_clean = sd_clean[1:]
    try:
        sd_num = int(sd_clean)
    except ValueError:
        sd_num = 1
    while sd_num > 7:
        sd_num -= 7
    while sd_num < 1:
        sd_num += 7
    base_pitch = scale_pitches[sd_num - 1]
    return (base_pitch + modifier) % 12


def root_to_pitch_class(root: int, tonic_pitch: int, scale: str, borrowed: str = "") -> int:
    actual_scale = borrowed if borrowed and borrowed in SCALE_INTERVALS else scale
    scale_pitches = get_scale_pitches(tonic_pitch, actual_scale)
    root_idx = (root - 1) % 7
    return scale_pitches[root_idx]


def get_chord_intervals(
        root: int,
        chord_type: int,
        tonic_pitch: int,
        scale: str,
        inversion: int = 0,
        alterations: List[str] = None,
        suspensions: List[int] = None,
        omits: List[int] = None,
        adds: List[int] = None,
        borrowed: str = ""
) -> List[int]:
    """
    计算和弦的音程结构
    关键修正：九度、十一度、十三度必须在七度之上叠加
    """
    if alterations is None:
        alterations = []
    if suspensions is None:
        suspensions = []
    if omits is None:
        omits = []
    if adds is None:
        adds = []

    actual_scale = borrowed if borrowed and borrowed in SCALE_INTERVALS else scale
    scale_pitches = get_scale_pitches(tonic_pitch, actual_scale)
    root_pitch = scale_pitches[(root - 1) % 7]

    def get_degree_pitch(degree: int) -> int:
        idx = (root - 1 + degree - 1) % 7
        return scale_pitches[idx]

    def interval_from_root(pitch: int) -> int:
        return (pitch - root_pitch) % 12

    # 收集和弦音（以半音数表示，相对于根音）
    chord_tones = []

    # 三度（或挂留音）
    if 4 in suspensions:
        third_interval = interval_from_root(get_degree_pitch(4))
    elif 2 in suspensions:
        third_interval = interval_from_root(get_degree_pitch(2))
    else:
        third_interval = interval_from_root(get_degree_pitch(3))
    if 3 not in omits:
        chord_tones.append(third_interval)

    # 五度
    fifth_interval = interval_from_root(get_degree_pitch(5))
    for alt in alterations:
        if alt in ('b5', '-5'):
            fifth_interval = (fifth_interval - 1)
            if fifth_interval <= 0:
                fifth_interval += 12
        elif alt in ('#5', '+5'):
            fifth_interval = (fifth_interval + 1)
    if 5 not in omits:
        chord_tones.append(fifth_interval)

    # 七度
    if chord_type >= 7:
        seventh_interval = interval_from_root(get_degree_pitch(7))
        for alt in alterations:
            if alt == 'b7':
                seventh_interval = 10
            elif alt in ('maj7', 'M7'):
                seventh_interval = 11
        if 7 not in omits:
            chord_tones.append(seventh_interval)

    # 九度 - 必须比七度高
    if chord_type >= 9:
        ninth_interval = interval_from_root(get_degree_pitch(2))
        # 九度应该在七度之上，通常是 13-14 半音
        if ninth_interval <= 4:
            ninth_interval += 12
        for alt in alterations:
            if alt == 'b9':
                ninth_interval -= 1
            elif alt == '#9':
                ninth_interval += 1
        if 9 not in omits:
            chord_tones.append(ninth_interval)

    # 十一度 - 必须比九度高
    if chord_type >= 11:
        eleventh_interval = interval_from_root(get_degree_pitch(4))
        # 十一度应该在九度之上，通常是 17-18 半音
        if eleventh_interval <= 7:
            eleventh_interval += 12
        for alt in alterations:
            if alt == '#11':
                eleventh_interval += 1
            elif alt == 'b11':
                eleventh_interval -= 1
        if 11 not in omits:
            chord_tones.append(eleventh_interval)

    # 十三度 - 必须比十一度高
    if chord_type >= 13:
        thirteenth_interval = interval_from_root(get_degree_pitch(6))
        # 十三度应该在十一度之上，通常是 20-21 半音
        if thirteenth_interval <= 10:
            thirteenth_interval += 12
        for alt in alterations:
            if alt == 'b13':
                thirteenth_interval -= 1
            elif alt == '#13':
                thirteenth_interval += 1
        if 13 not in omits:
            chord_tones.append(thirteenth_interval)

    # 附加音
    for add in adds:
        add_interval = interval_from_root(get_degree_pitch((add - 1) % 7 + 1))
        if add > 7 and add_interval < 12:
            add_interval += 12
        if add_interval not in chord_tones:
            chord_tones.append(add_interval)

    # 排序
    chord_tones = sorted(chord_tones)

    # 转换为相邻音程
    intervals = []
    prev = 0
    for tone in chord_tones:
        diff = tone - prev
        intervals.append(diff)
        prev = tone

    return intervals
