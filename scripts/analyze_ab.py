"""crisis_ui_v2 A/B 결과 분석.

입력
- experiments/crisis-ui-v2/data/simulated-events.jsonl  (scripts/simulate_ab.py 결과)
- experiments/crisis-ui-v2/data/real/*.jsonl           (운영 서버 /events/export 에서 매일 수집, 있으면)

핵심 지표: 위기 화면에 노출된 사용자 중 도움 전화(109) 버튼을 누른 사용자 비율 (고유 사용자 기준)
분석: 변형별 전환율, 차이의 95% 신뢰구간, 두 비율 z-검정, SRM(표본 비율 불일치) 검사,
      1주차 vs 2주차(신기함 효과), 페르소나 세그먼트별 효과, 일별 추이 차트.

출력: experiments/crisis-ui-v2/results.json, report.md, charts/*.png
"""  # noqa: E501
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments" / "crisis-ui-v2"
KST = timezone(timedelta(hours=9))
EXPOSURE, CONVERSION = "exposure", "help_click"
COLORS = {"control": "#257de0", "treatment": "#f47230"}
NAMES = {"control": "A · control (번호 목록)", "treatment": "B · treatment (공감 문구 + 전화 버튼)"}


# ── 통계 ────────────────────────────────────────────────────────────────────
def norm_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2))


def two_proportion(c_a: int, n_a: int, c_b: int, n_b: int) -> dict:
    p_a, p_b = c_a / n_a, c_b / n_b
    pooled = (c_a + c_b) / (n_a + n_b)
    se0 = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    z = (p_b - p_a) / se0 if se0 else 0.0
    se = math.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    diff = p_b - p_a
    return {
        "control_rate": p_a, "treatment_rate": p_b, "diff": diff,
        "ci95": [diff - 1.96 * se, diff + 1.96 * se],
        "relative_lift": diff / p_a if p_a else None,
        "z": z, "p_value": 2 * norm_sf(abs(z)),
    }


def srm(n_a: int, n_b: int, expected=(0.5, 0.5)) -> dict:
    total = n_a + n_b
    e_a, e_b = total * expected[0], total * expected[1]
    chi2 = (n_a - e_a) ** 2 / e_a + (n_b - e_b) ** 2 / e_b
    p = math.erfc(math.sqrt(chi2 / 2))  # 자유도 1 카이제곱
    return {"control": n_a, "treatment": n_b, "chi2": chi2, "p_value": p, "ok": p >= 0.001}


# ── 집계 ────────────────────────────────────────────────────────────────────
def load(paths) -> list:
    events = []
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                events.append(json.loads(line))
    return events


def kst_day(ts: str) -> str:
    return datetime.fromisoformat(ts).astimezone(KST).date().isoformat()


def user_metrics(events: list, keep=lambda e: True) -> dict:
    exposed, converted = defaultdict(set), defaultdict(set)
    for e in events:
        if e.get("experiment") and keep(e):
            if e["event"] == EXPOSURE:
                exposed[e["variant"]].add(e["user_id"])
    for e in events:
        if e.get("experiment") and keep(e) and e["event"] == CONVERSION:
            if e["user_id"] in exposed[e["variant"]]:
                converted[e["variant"]].add(e["user_id"])
    return {v: {"exposed": len(exposed[v]), "converted": len(converted[v]),
                "rate": len(converted[v]) / len(exposed[v]) if exposed[v] else 0.0}
            for v in ("control", "treatment")}


def compare(m: dict) -> dict | None:
    a, b = m["control"], m["treatment"]
    if not a["exposed"] or not b["exposed"]:
        return None
    return two_proportion(a["converted"], a["exposed"], b["converted"], b["exposed"])


def analyze(events: list) -> dict:
    days = sorted({kst_day(e["ts"]) for e in events})
    week1, week2 = set(days[:7]), set(days[7:])
    overall = user_metrics(events)
    w1 = user_metrics(events, lambda e: kst_day(e["ts"]) in week1)
    w2 = user_metrics(events, lambda e: kst_day(e["ts"]) in week2)
    daily = {d: user_metrics(events, lambda e, d=d: kst_day(e["ts"]) == d) for d in days}
    segments = sorted({(e.get("props") or {}).get("segment") for e in events} - {None})
    by_segment = {}
    for s in segments:
        m = user_metrics(events, lambda e, s=s: (e.get("props") or {}).get("segment") == s)
        by_segment[s] = {"metrics": m, "test": compare(m)}
    return {
        "days": [days[0], days[-1]] if days else [],
        "n_events": len(events),
        "overall": {"metrics": overall, "test": compare(overall),
                    "srm": srm(overall["control"]["exposed"], overall["treatment"]["exposed"])},
        "week1": {"metrics": w1, "test": compare(w1)},
        "week2": {"metrics": w2, "test": compare(w2)},
        "daily": daily,
        "by_segment": by_segment,
    }


# ── 차트 ────────────────────────────────────────────────────────────────────
def setup_font():
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import font_manager
    import matplotlib.pyplot as plt
    for path in Path("/usr/share/fonts").rglob("NotoSansCJK*"):
        font_manager.fontManager.addfont(str(path))
    names = {f.name for f in font_manager.fontManager.ttflist}
    for name in ("Noto Sans CJK KR", "Noto Sans CJK JP", "NanumGothic", "Malgun Gothic"):
        if name in names:
            plt.rcParams["font.family"] = name
            break
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#c8c8c8", "axes.labelcolor": "#666666",
                         "xtick.color": "#666666", "ytick.color": "#666666",
                         "axes.titlecolor": "#191919", "axes.unicode_minus": False})
    return plt


def chart_daily(res: dict, out: Path, label: str):
    plt = setup_font()
    days = list(res["daily"])
    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=150)
    ax.grid(axis="y", color="#ececec", linewidth=0.8)
    for v in ("control", "treatment"):
        ys = [res["daily"][d][v]["rate"] * 100 for d in days]
        ax.plot(range(len(days)), ys, color=COLORS[v], linewidth=2, marker="o", markersize=5,
                markeredgecolor="white", markeredgewidth=1.5, label=NAMES[v])
        ax.annotate(f"{ys[-1]:.0f}%", (len(days) - 1, ys[-1]), xytext=(8, 0),
                    textcoords="offset points", va="center", color="#191919", fontsize=9)
    if len(days) > 7:
        ax.axvline(6.5, color="#9c9c9c", linewidth=1, linestyle=(0, (3, 3)))
        top = ax.get_ylim()[1]
        ax.text(3, top * 0.97, "1주차", ha="center", color="#666666", fontsize=9)
        ax.text(10, top * 0.97, "2주차", ha="center", color="#666666", fontsize=9)
    ax.set_xticks(range(len(days)), [d[5:] for d in days], fontsize=8)
    ax.set_ylabel("전환율 (%) — 노출 사용자 중 109 버튼 클릭")
    ax.set_ylim(bottom=0)
    ax.set_title(f"일별 전환율 — crisis_ui_v2 [{label}]", loc="left", fontsize=12)
    ax.legend(frameon=False, loc="lower left", fontsize=9)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def chart_segments(res: dict, personas: dict, out: Path, label: str):
    plt = setup_font()
    rows = [(s, r["test"]) for s, r in res["by_segment"].items() if r["test"]]
    rows.sort(key=lambda r: r[1]["diff"])
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    ax.grid(axis="x", color="#ececec", linewidth=0.8)
    ax.set_axisbelow(True)
    ys = range(len(rows))
    diffs = [t["diff"] * 100 for _, t in rows]
    lo = [(t["diff"] - t["ci95"][0]) * 100 for _, t in rows]
    hi = [(t["ci95"][1] - t["diff"]) * 100 for _, t in rows]
    ax.barh(ys, diffs, height=0.6, color=COLORS["treatment"], edgecolor="white", linewidth=2)
    ax.errorbar(diffs, ys, xerr=[lo, hi], fmt="none", ecolor="#666666", elinewidth=1, capsize=3)
    ax.axvline(0, color="#9c9c9c", linewidth=1)
    labels = [f"{s} {personas.get(s, {}).get('alias', '')} · "
              f"{personas.get(s, {}).get('age_band', '')}" for s, _ in rows]
    ax.set_yticks(list(ys), labels, fontsize=9)
    ax.set_xlabel("B − A 전환율 차이 (%p), 막대 끝 선은 95% 신뢰구간")
    ax.set_title(f"페르소나 세그먼트별 효과 [{label}]", loc="left", fontsize=12)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


# ── 보고서 ──────────────────────────────────────────────────────────────────
def pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def pp(x: float) -> str:
    return f"{x * 100:+.1f}%p"


def table(m: dict, t: dict | None) -> list:
    rows = ["| 변형 | 노출 사용자 | 전환 사용자 | 전환율 |", "|---|---:|---:|---:|"]
    for v in ("control", "treatment"):
        rows.append(f"| {NAMES[v]} | {m[v]['exposed']:,} | {m[v]['converted']:,} | "
                    f"{pct(m[v]['rate'])} |")
    if t:
        rows += ["", f"- 차이 **{pp(t['diff'])}** (95% CI {pp(t['ci95'][0])} ~ {pp(t['ci95'][1])}),"
                 f" 상대 향상 {t['relative_lift'] * 100:+.0f}%, z = {t['z']:.2f}, "
                 f"p = {t['p_value']:.4f}"]
    return rows


def write_report(sim: dict, real: dict | None, meta: dict, personas: dict) -> str:
    o = sim["overall"]
    s = o["srm"]
    md = [
        "# 📊 crisis_ui_v2 A/B 테스트 결과 보고서 (2주)",
        "",
        "> ⚠️ **본 결과의 주 데이터는 시뮬레이션이다.** 사용자 행동 확률은 LLM 이 만든 가상 페르소나"
        "(`experiments/personas/personas.json`)에서 왔고 실제 사용자가 아니다. 변형 할당은 앱과 같은"  # noqa: E501
        " `assign()` 코드를 그대로 사용했다. 운영 서버에서 실제로 모은 이벤트는 아래 '실제 수집' 절에 따로 적었다.",  # noqa: E501
        "",
        "| 항목 | 내용 |", "|---|---|",
        "| 가설 | 위기 감지 화면에 공감 문구와 큰 '109 전화' 버튼(B)을 보여 주면, 번호 목록(A)보다 "
        "도움 연결 행동이 늘어난다 |",
        "| 핵심 지표 | 위기 화면 노출 사용자 중 109 버튼 클릭 사용자 비율 (고유 사용자) |",
        "| 가드레일 | SRM(표본 비율) 정상, 위기 감지 화면 오류 없음 |",
        "| 할당 | `crisis_ui_v2` 50/50, FNV-1a 해시(사용자별 고정) |",
        f"| 기간 | {sim['days'][0]} ~ {sim['days'][1]} (14일) |",
        f"| 시뮬레이션 | 가상 사용자 {meta['users']:,}명, seed {meta['seed']}, 이벤트 "
        f"{meta['events']:,}개, 2주차 신기함 효과 감소 {meta['novelty_decay']:.0%} 가정 |",
        "",
        "## 1. 전체 결과",
        "",
        *table(o["metrics"], o["test"]),
        f"- SRM 검사: A {s['control']:,} / B {s['treatment']:,}, χ² = {s['chi2']:.2f}, "
        f"p = {s['p_value']:.3f} → {'✅ 정상' if s['ok'] else '❌ 표본 비율 이상 — 결과 신뢰 불가'}",  # noqa: E501
        "",
        "![일별 전환율](charts/daily-conversion.png)",
        "",
        "## 2. 1주차 vs 2주차 (신기함 효과)",
        "",
        "**1주차**", "", *table(sim["week1"]["metrics"], sim["week1"]["test"]), "",
        "**2주차**", "", *table(sim["week2"]["metrics"], sim["week2"]["test"]), "",
        "## 3. 페르소나 세그먼트별",
        "",
        "| 세그먼트 | A 전환율 | B 전환율 | 차이 (95% CI) | p |", "|---|---:|---:|---|---:|",
    ]
    for seg, r in sim["by_segment"].items():
        t = r["test"]
        if not t:
            continue
        p = personas.get(seg, {})
        md.append(f"| {seg} {p.get('alias', '')} ({p.get('context', '')}) | "
                  f"{pct(t['control_rate'])} | {pct(t['treatment_rate'])} | "
                  f"{pp(t['diff'])} ({pp(t['ci95'][0])} ~ {pp(t['ci95'][1])}) | "
                  f"{t['p_value']:.3f} |")
    md += ["", "![세그먼트별 효과](charts/segment-lift.png)", "", "## 4. 실제 수집 데이터", ""]
    if real and real["n_events"]:
        md += [f"운영 서버(`https://maeumi-api.onrender.com`)에서 `experiment-collect.yml` 이 매일 "
               f"모은 이벤트 {real['n_events']}개 ({real['days'][0]} ~ {real['days'][-1]}).", "",
               *table(real["overall"]["metrics"], real["overall"]["test"]), "",
               "- 표본이 매우 작아 통계적 결론에는 쓰지 않는다. 수집 파이프라인이 실제로 동작하고, "
               "서버의 변형 검증을 통과한 이벤트만 쌓인다는 것을 확인하는 용도다."]
    else:
        md += ["아직 수집된 실제 이벤트가 없다. `experiment-collect.yml` 이 매일 운영 서버의 "
               "`/events/export` 를 `data/real/` 에 저장한다."]
    md += ["", "## 5. 결론", "", "→ [`decision.md`](decision.md) (Pivot / Persevere 결정 기록)", "",
           "---", "_`scripts/analyze_ab.py` 로 자동 생성_"]
    return "\n".join(md) + "\n"


def main() -> int:
    sim_path = EXP / "data" / "simulated-events.jsonl"
    if not sim_path.exists():
        print("시뮬레이션 데이터가 없습니다. 먼저 scripts/simulate_ab.py 를 실행하세요.")
        return 1
    meta = json.loads((EXP / "data" / "simulation-meta.json").read_text(encoding="utf-8"))
    personas = {p["id"]: p for p in json.loads(
        (ROOT / "experiments" / "personas" / "personas.json").read_text(encoding="utf-8"))
        ["personas"]}
    sim = analyze(load([sim_path]))
    real_files = sorted((EXP / "data" / "real").glob("*.jsonl"))
    real = analyze(load(real_files)) if real_files else None
    (EXP / "charts").mkdir(parents=True, exist_ok=True)
    chart_daily(sim, EXP / "charts" / "daily-conversion.png", "시뮬레이션")
    chart_segments(sim, personas, EXP / "charts" / "segment-lift.png", "시뮬레이션")
    results = {"simulation": sim, "real": real, "simulation_meta": meta}
    (EXP / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")
    (EXP / "report.md").write_text(write_report(sim, real, meta, personas), encoding="utf-8")
    t = sim["overall"]["test"]
    print(f"A {pct(t['control_rate'])} vs B {pct(t['treatment_rate'])}  diff {pp(t['diff'])} "
          f"CI [{pp(t['ci95'][0])}, {pp(t['ci95'][1])}] p={t['p_value']:.4g}  "
          f"SRM p={sim['overall']['srm']['p_value']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
