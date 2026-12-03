#!/usr/bin/env python3
"""
Generate expressive Chinese voiceover (zh-CN-YunjianNeural, Sports/Passion),
exact frame-accurate scene timings + subtitles, warm documentary groove BGM,
and crisp editorial SFX for the Remotion video.
"""
from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path

import edge_tts
import numpy as np
from scipy.io import wavfile

FPS = 30
VOICE = "zh-CN-YunjianNeural"
RATE = "+9%"

ROOT = Path("/home/antigravity/manchester_derby_video")
AUDIO_DIR = ROOT / "public" / "audio"
DATA_DIR = ROOT / "src" / "data"

SCENES = [
    {
        "id": "scene1_hook",
        "lines": [
            "如果两年前有人跟你说，下个赛季英冠联赛有可能上演曼市德比，你肯定觉得他疯了。",
            "但就在二零二六年十二月，我扒完近十一年近四千场英超数据，跑了十万次模拟之后发现——",
            "这事儿的概率，居然高达百分之五点四三，差不多十八分之一！",
        ],
    },
    {
        "id": "scene2_crisis",
        "lines": [
            "为啥突然这么魔幻？因为曼彻斯特两家豪门，头一回撞上了史上最离谱的双线危机。",
            "曼联这边，前十三轮只赢了一场，积八分排倒数第二，换上波切蒂诺照样连吃两个零比四。",
            "曼城那边，球场上倒是高居第二，但九月底刚被裁定一百一十五项指控里一百一十四项成立，涉案超过九亿英镑，全英格兰都在等一个结果：到底要扣多少分。",
        ],
    },
    {
        "id": "scene3_paradox",
        "lines": [
            "但这里面藏着一个特好玩的数学悖论。",
            "威廉希尔给曼城降级开五赔四，给曼联降级开一赔五，小学生拿计算器一乘，双双降级怎么也得百分之九点多吧？",
            "结果庄家开出的双降英冠赔率，居然高达一赔四十，隐含概率只有百分之二点四。庄家是算术不好，还是看穿了什么？",
        ],
    },
    {
        "id": "scene4_united_xg",
        "lines": [
            "第一个坑，很多人只看积分榜，觉得曼联铁定完了。过去十年，十三轮拿八分以下的球队，近八成都降级了。",
            "但把逐场预期进球一扒，曼联进攻端其实排英超前六，实际净胜球比预期整整少了九点二四球，属于倒霉到家了。",
            "当然，他们场均丢两个预期进球也是真漏勺。把上季底子、xG和交易所闭盘赔率三路融合之后，曼联真实降级率其实只有两成出头。",
        ],
    },
    {
        "id": "scene5_courtroom",
        "lines": [
            "第二个坑在伦敦法庭。就算曼城一月份上诉失败，后面还有量刑听证、量刑上诉，律师团还能冲进高等法院申请暂缓执行。",
            "只要把流程拖过二零二七年六月初的赛季截止线，罚分就得顺延到下下个赛季，明年英冠照样没德比。",
            "更绝的是，就算各队投票直接驱逐曼城，按章程新球队默认得从第四级别英乙踢起，除非七十二家俱乐部投票特批进英冠。",
        ],
    },
    {
        "id": "scene6_crowding",
        "lines": [
            "但最反直觉的，其实是第三层：降级名额挤出效应。",
            "英超每个赛季铁打不动只降三支队。如果曼城真被重扣五六十分锁死垫底，剩下十九支队就只争两个降级坑位，保级线硬生生往下掉二点七分。",
            "曼城掉下去的那一刻，反而顺手拉了同城死敌一把——曼联的条件降级率直接从百分之二十五砍到十五点七！",
            "哪怕明天英超直接扣曼城一百分，明年英冠曼市德比的天花板也只有百分之十五点七，直接相乘会整整高估近四成。",
        ],
    },
    {
        "id": "scene7_results",
        "lines": [
            "把剩余两百五十一场真实赛程和司法流程彻底耦合，跑完十万次模拟，最终答案落地：基准情景百分之五点四三，保守情景二点三四，刚好对上威廉希尔的一赔四十，严厉情景冲到八点四四。",
            "而一百二十万条二阶贝叶斯模拟给出的最大意外是：决定明年英冠有没有曼市德比的最大变量，居然不在法庭，而在老特拉福德——",
            "波切蒂诺能不能稳住曼联，一个人独占了近七成的悬念。",
        ],
    },
    {
        "id": "scene8_outro",
        "lines": [
            "当然，咱也不是普奇神父，开不了天堂制造把时间直接加速到明年五月。",
            "论文和全部代码已经开源打包好了，接下来要做的就一件事——",
            "备好瓜子，一月下旬看伦敦宣判，三月份看伊蒂哈德德比，咱们一起等现实开奖！",
        ],
    },
]


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ]).decode().strip()
    return float(out)


async def synth_line(text: str, out_mp3: Path) -> float:
    comm = edge_tts.Communicate(text, VOICE, rate=RATE)
    await comm.save(str(out_mp3))
    return ffprobe_duration(out_mp3)


async def generate_all_voiceovers() -> dict:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    timeline = []
    cur_frame = 0

    for sc in SCENES:
        sid = sc["id"]
        line_files = []
        subtitles = []
        sc_start_sec = 0.0
        pause_between = 0.14  # snappy editorial breath

        for idx, line in enumerate(sc["lines"]):
            lpath = AUDIO_DIR / f"{sid}_line{idx}.mp3"
            dur = await synth_line(line, lpath)
            line_files.append(lpath)
            subtitles.append({
                "text": line,
                "startFrame": int(round(sc_start_sec * FPS)),
                "endFrame": int(round((sc_start_sec + dur) * FPS)),
            })
            sc_start_sec += dur + pause_between

        # Pad scene tail slightly for clean visual transition
        tail_pad = 0.35
        total_scene_sec = sc_start_sec - pause_between + tail_pad

        # Concatenate scene lines with clean silence gaps into one scene MP3
        filter_parts = []
        inputs = []
        for i, lf in enumerate(line_files):
            inputs.extend(["-i", str(lf)])
            filter_parts.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo[a{i}]")
            if i < len(line_files) - 1:
                filter_parts.append(f"anullsrc=r=44100:cl=stereo:d={pause_between:.3f}[s{i}]")
        filter_parts.append(f"anullsrc=r=44100:cl=stereo:d={tail_pad:.3f}[tail]")

        concat_seq = []
        for i in range(len(line_files)):
            concat_seq.append(f"[a{i}]")
            if i < len(line_files) - 1:
                concat_seq.append(f"[s{i}]")
        concat_seq.append("[tail]")
        n_segs = len(concat_seq)
        filter_complex = ";".join(filter_parts) + f";{''.join(concat_seq)}concat=n={n_segs}:v=0:a=1[out]"

        scene_mp3 = AUDIO_DIR / f"{sid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", *inputs, "-filter_complex", filter_complex, "-map", "[out]",
             "-c:a", "libmp3lame", "-b:a", "192k", str(scene_mp3)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        # Clean individual line files
        for lf in line_files:
            lf.unlink(missing_ok=True)

        actual_dur = ffprobe_duration(scene_mp3)
        dur_frames = int(np.ceil(actual_dur * FPS))
        timeline.append({
            "id": sid,
            "audio": f"audio/{sid}.mp3",
            "startFrame": cur_frame,
            "durationInFrames": dur_frames,
            "durationSec": round(actual_dur, 3),
            "subtitles": subtitles,
        })
        cur_frame += dur_frames
        print(f"  [TTS] {sid:<18}: {actual_dur:5.2f}s ({dur_frames:4d} frames)")

    meta = {
        "fps": FPS,
        "totalFrames": cur_frame,
        "totalSeconds": round(cur_frame / FPS, 2),
        "scenes": timeline,
    }
    return meta


def generate_bgm_and_sfx(total_sec: float) -> None:
    """
    Synthesize a warm, subtle Vox/documentary lo-fi rhythmic groove BGM (104 BPM)
    plus crisp tactile SFX (whoosh, impact, pop) using numpy/scipy + ffmpeg.
    """
    sr = 44100
    dur = total_sec + 3.0
    n = int(dur * sr)
    t = np.arange(n) / sr

    bpm = 104.0
    beat_sec = 60.0 / bpm
    bar_sec = 4.0 * beat_sec

    # 4-bar minor-9 editorial progression: Dm9 -> Bbmaj7 -> Gm9 -> A7sus4
    chords = [
        [146.83, 220.00, 261.63, 329.63, 349.23],  # Dm9
        [116.54, 174.61, 220.00, 293.66, 349.23],  # Bbmaj7
        [98.00, 196.00, 233.08, 293.66, 349.23],   # Gm9
        [110.00, 164.81, 220.00, 293.66, 329.63],  # A7sus4
    ]
    bass_notes = [73.42, 58.27, 98.00, 55.00]

    bgm = np.zeros(n, dtype=np.float64)
    n_bars = int(np.ceil(dur / bar_sec))

    for bar in range(n_bars):
        c_idx = bar % 4
        t0 = bar * bar_sec
        i0 = int(t0 * sr)
        i1 = min(n, int((t0 + bar_sec) * sr))
        tb = np.arange(i1 - i0) / sr

        # Warm electric piano Rhodes-like pad (gentle attack, mellow decay)
        env_pad = (1.0 - np.exp(-tb / 0.045)) * np.exp(-tb / 2.2)
        chord_sig = np.zeros_like(tb)
        for freq in chords[c_idx]:
            chord_sig += 0.14 * np.sin(2 * np.pi * freq * tb) + 0.03 * np.sin(4 * np.pi * freq * tb)
        bgm[i0:i1] += chord_sig * env_pad

        # Rhythmic subtle pizzicato/marimba pulse on 8th-note syncopation
        for step in [0.0, 0.75, 1.5, 2.0, 2.75, 3.5]:
            ts = t0 + step * beat_sec
            si0 = int(ts * sr)
            plen = int(0.18 * sr)
            si1 = min(n, si0 + plen)
            if si1 <= si0:
                continue
            tp = np.arange(si1 - si0) / sr
            f_pick = chords[c_idx][int(step * 2) % len(chords[c_idx])] * 2.0
            env_p = np.exp(-tp / 0.045)
            bgm[si0:si1] += 0.055 * np.sin(2 * np.pi * f_pick * tp) * env_p

        # Soft muted bass on beat 1 & 3
        for b_step in [0.0, 2.0]:
            ts = t0 + b_step * beat_sec
            si0 = int(ts * sr)
            blen = int(0.65 * sr)
            si1 = min(n, si0 + blen)
            if si1 <= si0:
                continue
            tp = np.arange(si1 - si0) / sr
            f_b = bass_notes[c_idx]
            env_b = (1.0 - np.exp(-tp / 0.015)) * np.exp(-tp / 0.35)
            bgm[si0:si1] += 0.24 * np.sin(2 * np.pi * f_b * tp) * env_b

        # Subtle documentary kick on 1 & 3 and soft shaker tick on off-beats
        for k_step in [0.0, 2.0]:
            ts = t0 + k_step * beat_sec
            si0 = int(ts * sr)
            klen = int(0.16 * sr)
            si1 = min(n, si0 + klen)
            if si1 <= si0:
                continue
            tp = np.arange(si1 - si0) / sr
            f_k = 48.0 + 75.0 * np.exp(-tp / 0.022)
            phase = 2 * np.pi * np.cumsum(f_k) / sr
            bgm[si0:si1] += 0.22 * np.sin(phase) * np.exp(-tp / 0.065)

        rng = np.random.default_rng(bar + 100)
        for h_step in [0.5, 1.5, 2.5, 3.5]:
            ts = t0 + h_step * beat_sec
            si0 = int(ts * sr)
            hlen = int(0.035 * sr)
            si1 = min(n, si0 + hlen)
            if si1 <= si0:
                continue
            tp = np.arange(si1 - si0) / sr
            noise = rng.standard_normal(si1 - si0)
            # simple high-pass via first difference
            hp = np.diff(noise, prepend=0.0)
            bgm[si0:si1] += 0.028 * hp * np.exp(-tp / 0.012)

    # Smooth fade in/out
    fade_in = np.minimum(1.0, t / 1.5)
    fade_out = np.minimum(1.0, np.maximum(0.0, (dur - t) / 2.5))
    bgm *= fade_in * fade_out
    bgm = bgm / (np.max(np.abs(bgm)) + 1e-6) * 0.72

    bgm_wav = Path("/tmp/bgm.wav")
    wavfile.write(bgm_wav, sr, (bgm * 32767).astype(np.int16))
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(bgm_wav), "-af", "lowpass=f=6500,volume=0.22",
         "-c:a", "libmp3lame", "-b:a", "160k", str(AUDIO_DIR / "bgm.mp3")],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    # Crisp subtle SFX: paper whoosh, low broadcast impact, clean UI pop
    rng = np.random.default_rng(42)
    # 1. Whoosh (0.35s)
    tw = np.arange(int(0.35 * sr)) / sr
    wh = np.convolve(rng.standard_normal(len(tw)), np.ones(18) / 18.0, mode="same")
    wh *= np.sin(np.pi * tw / 0.35) ** 1.6
    wh = wh / (np.max(np.abs(wh)) + 1e-6) * 0.45
    wavfile.write("/tmp/sfx_whoosh.wav", sr, (wh * 32767).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-i", "/tmp/sfx_whoosh.wav", "-c:a", "libmp3lame", "-b:a", "128k",
                    str(AUDIO_DIR / "sfx_whoosh.mp3")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 2. Impact thud (0.45s)
    ti = np.arange(int(0.45 * sr)) / sr
    fi = 42.0 + 95.0 * np.exp(-ti / 0.035)
    imp = 0.75 * np.sin(2 * np.pi * np.cumsum(fi) / sr) * np.exp(-ti / 0.14)
    imp += 0.12 * rng.standard_normal(len(ti)) * np.exp(-ti / 0.02)
    imp = imp / (np.max(np.abs(imp)) + 1e-6) * 0.75
    wavfile.write("/tmp/sfx_impact.wav", sr, (imp * 32767).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-i", "/tmp/sfx_impact.wav", "-c:a", "libmp3lame", "-b:a", "128k",
                    str(AUDIO_DIR / "sfx_impact.mp3")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 3. Clean pop (0.14s)
    tp = np.arange(int(0.14 * sr)) / sr
    fp = 520.0 + 380.0 * np.exp(-tp / 0.015)
    pop = np.sin(2 * np.pi * np.cumsum(fp) / sr) * np.exp(-tp / 0.032)
    pop = pop / (np.max(np.abs(pop)) + 1e-6) * 0.45
    wavfile.write("/tmp/sfx_pop.wav", sr, (pop * 32767).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-i", "/tmp/sfx_pop.wav", "-c:a", "libmp3lame", "-b:a", "128k",
                    str(AUDIO_DIR / "sfx_pop.mp3")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"  [BGM+SFX] Synthesized {dur:.1f}s groove BGM + 3 SFX cleanly!")


async def main() -> None:
    print("Synthesizing expressive Chinese voiceover (zh-CN-YunjianNeural)...")
    meta = await generate_all_voiceovers()
    generate_bgm_and_sfx(meta["totalSeconds"])
    out_json = DATA_DIR / "timeline.json"
    out_json.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDONE! Total video length: {meta['totalSeconds']:.2f}s ({meta['totalFrames']} frames @ {FPS}fps)")
    print(f"Saved timeline to {out_json}")


if __name__ == "__main__":
    asyncio.run(main())
