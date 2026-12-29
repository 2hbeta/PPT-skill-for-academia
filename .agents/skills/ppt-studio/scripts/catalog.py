"""Rebuild readable policy views from the four native profiles. No network access."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import layout_rank
import wording

def readable(profiles, rubric):
    """Views are also checked during offline self-test, including numeric criteria."""
    for key, profile in profiles.items():
        if profile["rubric"] != rubric["weights"]:
            raise ValueError("风格权重或评分口径不一致 " + key)
        lines = [
            f'# {profile["name"]} · v{profile["revision"]}', "",
            "以下按当前风格库原文导出。只在适用场景采用。本次具体要求、证据与安全边界优先。", "",
        ]
        lines += [f'{i}. {r["instruction"]}' for i, r in enumerate(profile["rules"], 1)]
        if key == "academic":
            ac = profile["academic"]
            lines += ["", "## 校准后的措辞与切页建议", "",
                      "以下按语境选用。任一建议都不能用来补足缺失证据。", "",
                      wording.wording_guidance(ac["page"]), "",
                      layout_rank.pagination_guidance(ac["defaults"])]
        yield "memory/" + key + ".md", "\n".join(lines) + "\n"

    lines = ["# 人工确认的评分口径", "",
             "给出目标分时，执行[整稿复评与返修](goal.md)。", "",
             "四项均为 1–10 分。先对每个维度求各页平均，再乘对应百分比并折合成百分制。总分不能掩盖事实错误。", ""]
    criteria = profiles["academic"]["criteria"]
    for d in rubric["dimensions"]:
        lines += [f'## {d["name"]} · {d["weight"]}%', "", d["guide"], ""]
        lines += ["- " + c["criterion"] for c in criteria if c["dimension"] == d["id"]]
        lines.append("")
    lines += ["## 分数参照", ""] + ["- " + item for item in rubric["anchors"]]
    lines += ["", "逐项提供失分页码、可见依据、影响和下一步。另列原图缺失、数据与单位错误、推断过度、隐私、不可读等交付阻碍。无实际画面不可声称已完成视觉评分。正式细则来自学术会议，其他风格只沿用四维权重与本风格规则。", "",
              "## 相邻页面复核", "",
              "科研制稿和单独评审必须逐组执行[切页裁判](cut-judgment.md)。可读性问题归图表或排版，错误的推理或顺序归内容与主题匹配。同一问题不重复扣分。每组另记通过、返修或待核。结论须可追溯到这一版实际画面和逐屏证据。评分不能抵消失去科学依据的切换。", "",
              "按[示例](../references/sequence-guide.md)对照前后实页。先区分终态构图和证据出场，不以翻页次数打分。参照跳动、读数无法对应、讲稿抢先报告未展示结果时，指出具体相邻页、该保留哪一项、该延迟哪一句。独立证据拆开。简单对照即使只用一页也可通过。只修当前组并复核两端。该检查沿用原四维评分，不另加分。"]
    yield "judge/rubric.md", "\n".join(lines) + "\n"

def verify(profiles, version):
    rubric = json.loads((ROOT / "judge/rubric.json").read_bytes())
    if version["rubric"] != rubric["weights"]:
        raise ValueError("四维权重与版本清单不一致")
    for name, content in readable(profiles, rubric):
        if (ROOT / name).read_text(encoding="utf-8") != content:
            raise ValueError("规则说明与配置不一致 " + name)

def rebuild():
    """Only update the previously registered views and hashes, never add local work."""
    base = ROOT.parents[2]
    outer = base / "manifest.json"
    manifest = json.loads(outer.read_bytes())
    inner = ROOT / "integrity.json"
    integrity = json.loads(inner.read_bytes())
    version = json.loads((ROOT / "memory/version.json").read_bytes())
    profiles = {k: json.loads((ROOT / "memory" / (k + ".pptprofile.json")).read_bytes())["payload"]
                for k in version["profiles"]}
    rubric = json.loads((ROOT / "judge/rubric.json").read_bytes())
    for name, content in list(readable(profiles, rubric)):
        target = ROOT / name
        if target.is_symlink() or target.resolve().parent != ROOT / Path(name).parent:
            raise ValueError("规则说明路径异常")
        target.write_bytes(content.encode("utf-8"))
    def update(parent, record, output):
        for name in record["files"]:
            file = parent / name
            if file.is_symlink() or not file.resolve().is_relative_to(parent):
                raise ValueError("校验路径异常")
            record["files"][name] = hashlib.sha256(file.read_bytes()).hexdigest()
        output.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    integrity["request_sha256"] = hashlib.sha256((base / "学术PPT需求模板.txt").read_bytes()).hexdigest()
    integrity["offline_sha256"] = hashlib.sha256((base / "离线应急.html").read_bytes()).hexdigest()
    update(ROOT, integrity, inner)
    update(base, manifest, outer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="维护者工具，仅在已审核的发布目录更新原有清单。")
    parser.add_argument("--write", action="store_true", required=True)
    parser.parse_args()
    rebuild()
