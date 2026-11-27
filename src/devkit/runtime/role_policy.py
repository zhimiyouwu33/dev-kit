"""Resolve a role on one host from the project config at the dispatch revision."""

import os
import tomllib

try:
    from .gen_adapters_build import CODEX_EFFORTS
except ImportError:
    from gen_adapters_build import CODEX_EFFORTS


def current_host():
    if os.environ.get("CLAUDECODE"):
        return "claude"
    if os.environ.get("CODEX_THREAD_ID") or os.environ.get("CODEX_SESSION_ID"):
        return "codex"
    return None


def select(config_text, host, role="node", unavailable=()):
    if host not in {"claude", "codex"}:
        raise ValueError("请指定当前宿主 claude 或 codex")
    config = tomllib.loads(config_text)
    dispatch = config.get("dispatch", {})
    tier = dispatch.get("node_tier", "standard")
    entry = {}
    if role != "node":
        entry = config.get("subagents", {}).get(role)
        if not entry or not entry.get("enabled", True) or (host == "claude" and entry.get("codex_only")):
            raise ValueError(f"{host} 未登记可用角色 {role}")
        tier = entry["tier"]
    tiers = config.get("tiers", {})
    settings = tiers[tier] if "dispatch" in config or role != "node" else tiers.get(tier, {})
    settings = settings.get(host, {})
    model = settings.get("model", "")
    effort = entry.get("codex_effort", settings.get("effort", "")) if host == "codex" else settings.get("effort", "")
    levels = CODEX_EFFORTS if host == "codex" else {"low", "medium", "high", "max", "xhigh"}
    if not isinstance(model, str) or not isinstance(effort, str) or (effort and effort not in levels):
        raise ValueError(f"档位 {tier} 的模型或深度无效")
    alternatives = settings.get("alternatives", [])
    if not isinstance(alternatives, list) or not all(isinstance(v, str) and v.strip() for v in alternatives):
        raise ValueError("alternatives 需要本宿主同等能力的模型名称列表")
    lower = {"standard": ("light",), "deep": ("standard", "light")}.get(tier, ())
    weaker = {tiers.get(t, {}).get(host, {}).get("model") for t in lower}
    if weaker.intersection(alternatives):
        raise ValueError("替代模型已登记为较低能力档位")
    models = [model, *alternatives]
    if len(set(models)) != len(models):
        raise ValueError("模型备选重复")
    limit = settings.get("max_attempts", 1)
    if type(limit) is not int or limit < 1:
        raise ValueError("max_attempts 必须是正整数")
    failed = set(unavailable)
    if failed - set(models):
        raise ValueError("不可用模型未列入本档位，无法核对剩余预算")
    for candidate in models[:limit]:
        if candidate not in failed and len(failed) < limit:
            return tier, candidate, effort
    raise ValueError(f"{host} 的 {role} 缺少预算内已获准的同档模型，当前工作延期")
