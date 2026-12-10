"""ffmpeg helpers: mix audio layers onto a film, probe results. Uses the bundled imageio-ffmpeg binary."""
import subprocess, json, re
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()


def run(*args):
    r = subprocess.run([FF, "-y", "-hide_banner", *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    return r.stderr


def mix(video, layers, out):
    """layers: [{'file':..., 'start':sec, 'gain':0-1, 'fade_out':sec}] -> video with mixed audio."""
    ins, filt, labels = ["-i", video], [], []
    for i, L in enumerate(layers, start=1):
        ins += ["-i", L["file"]]
        d = int(L.get("start", 0) * 1000)
        f = f"[{i}:a]adelay={d}|{d},volume={L.get('gain', 1.0)}"
        if L.get("fade_out"):
            f += f",afade=t=out:st={L.get('fade_st', 0)}:d={L['fade_out']}"
        filt.append(f + f"[a{i}]"); labels.append(f"[a{i}]")
    filt.append("".join(labels) + f"amix=inputs={len(layers)}:normalize=0[aout]")
    run(*ins, "-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-shortest", out)
    return out


def probe(path):
    err = subprocess.run([FF, "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    return {"seconds": int(dur[1]) * 3600 + int(dur[2]) * 60 + float(dur[3]) if dur else None,
            "has_audio": "Audio:" in err, "has_video": "Video:" in err}
