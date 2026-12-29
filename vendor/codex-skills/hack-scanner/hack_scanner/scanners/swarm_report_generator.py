# from-source-of: Pentest-Swarm-AI (internal/agent/report/)
# æŠ¥å‘Šç”Ÿæˆæ¨¡å— â€” å°†æ‰«æå‘ç°ç»“æœè½¬æ¢ä¸ºä¸“ä¸šæ¸—é€æµ‹è¯•æŠ¥å‘Š
"""
æŠ¥å‘Šç”Ÿæˆå™¨ï¼Œæ”¯æŒ Markdownã€SARIFã€Bugcrowdã€HackerOne ç­‰æ ¼å¼è¾“å‡ºã€‚
æ ¸å¿ƒç®—æ³•æºè‡ª Pentest-Swarm-AI çš„:
  - report/renderer.go     -> Markdown/HTML/SARIF æ¸²æŸ“
  - report/sarif.go        -> SARIF 2.1.0 JSON æ ¼å¼
  - report/submission.py   -> Bugcrowd/HackerOne æäº¤æ¨¡æ¿
  - report/templates/*     -> å¹³å°ä¸“ç”¨æäº¤æ¨¡æ¿
"""

import json
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


# ---------------------------------------------------------------------------
# æ•°æ®ç±»å‹å®šä¹‰ (å¯¹åº” pipeline.PentestReport / Pipeline.ReportFinding)
# ---------------------------------------------------------------------------

class ReportFormat(str, Enum):
    """æŠ¥å‘Šè¾“å‡ºæ ¼å¼"""
    MARKDOWN = "markdown"       # GitHub-flavored Markdown
    JSON = "json"               # ç»“æ„åŒ– JSON
    HTML = "html"               # è‡ªåŒ…å« HTMLï¼ˆå«æš—è‰²ä¸»é¢˜ï¼‰
    SARIF = "sarif"             # SARIF 2.1.0 (GitHub Code Scanning)
    BUGBOUNTY = "bugcrowd"      # Bugcrowd æäº¤æ¨¡æ¿
    HACKERONE = "hackerone"     # HackerOne æäº¤æ¨¡æ¿


@dataclass
class Evidence:
    """å•æ¡è¯æ®"""
    type: str = ""           # screenshot / http_request / response_header / proof_text
    content: str = ""        # è¯æ®å†…å®¹
    timestamp: str = ""      # æ—¶é—´æˆ³
    description: str = ""    # æè¿°


@dataclass
class ReportFinding:
    """æŠ¥å‘Šä¸­çš„å•æ¡å‘ç°"""
    id: str = ""
    title: str = ""
    severity: str = "info"
    cvss_score: float = 0.0
    cvss_vector: str = ""
    description: str = ""
    evidence: List[Evidence] = field(default_factory=list)
    remediation: str = ""
    affected_components: List[str] = field(default_factory=list)
    references: List[str] = field(default_factory=list)
    cve_ids: List[str] = field(default_factory=list)


@dataclass
class RiskSummary:
    """é£é™©ç»Ÿè®¡æ‘˜è¦"""
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0
    info_count: int = 0

    @property
    def overall_risk(self) -> str:
        if self.critical_count > 0:
            return "critical"
        elif self.high_count > 0:
            return "high"
        elif self.medium_count > 0:
            return "medium"
        else:
            return "low"


@dataclass
class RemediationItem:
    """ä¿®å¤é¡¹"""
    priority: int = 0
    finding: str = ""
    action: str = ""
    effort: str = ""
    impact: str = ""


@dataclass
class PentestReport:
    """å®Œæ•´çš„æ¸—é€æµ‹è¯•æŠ¥å‘Šï¼ˆå¯¹åº” pipeline.PentestReportï¼‰"""
    id: str = ""
    campaign_id: str = ""
    target: str = ""
    objective: str = ""
    executive_summary: str = ""
    findings: List[ReportFinding] = field(default_factory=list)
    risk_summary: RiskSummary = field(default_factory=RiskSummary)
    attack_narrative: str = ""
    remediation_plan: List[RemediationItem] = field(default_factory=list)
    generated_at: str = ""
    roi_footer: str = ""


# ---------------------------------------------------------------------------
# æŠ¥å‘Šç”Ÿæˆå™¨ (å¯¹åº” renderer.go Renderer)
# ---------------------------------------------------------------------------

class ReportGenerator:
    """
    æŠ¥å‘Šç”Ÿæˆå™¨ â€” å°†æ¸—é€æµ‹è¯•å‘ç°è½¬æ¢ä¸ºå¤šç§æ ¼å¼çš„ä¸“ä¸šæŠ¥å‘Šã€‚

    æ”¯æŒæ ¼å¼ï¼š
        - MARKDOWN:   GitHub-flavored Markdown æŠ¥å‘Šï¼ˆä¸»æŠ¥å‘Šï¼‰
        - SARIF:      SARIF 2.1.0 JSONï¼ˆé›†æˆåˆ° GitHub Code Scanningï¼‰
        - BUGBOUNTY:  Bugcrowd å¹³å°æäº¤æ¨¡æ¿
        - HACKERONE:  HackerOne å¹³å°æäº¤æ¨¡æ¿
    """

    def __init__(self):
        self._template_cache: dict = {}

    def generate(self, report: PentestReport, fmt: ReportFormat = ReportFormat.MARKDOWN) -> str:
        """
        ç”ŸæˆæŠ¥å‘Šå­—ç¬¦ä¸²ã€‚

        Args:
            report: æ¸—é€æµ‹è¯•æŠ¥å‘Šå¯¹è±¡
            fmt:    è¾“å‡ºæ ¼å¼æšä¸¾

        Returns:
            æ ¼å¼åŒ–åçš„æŠ¥å‘Šæ–‡æœ¬/JSON/HTML
        """
        if fmt == ReportFormat.MARKDOWN:
            return self._to_markdown(report)
        elif fmt == ReportFormat.SARIF:
            return self._to_sarif(report)
        elif fmt == ReportFormat.BUGBOUNTY:
            return self._to_bugcrowd(report)
        elif fmt == ReportFormat.HACKERONE:
            return self._to_hackerone(report)
        elif fmt == ReportFormat.JSON:
            return json.dumps(self._report_to_dict(report), indent=2, ensure_ascii=False)
        elif fmt == ReportFormat.HTML:
            md = self._to_markdown(report)
            return self._html_wrap(md, report.target)
        else:
            raise ValueError(f"ä¸æ”¯æŒçš„æŠ¥å‘Šæ ¼å¼: {fmt}")

    def generate_finding_submission(self, finding: ReportFinding,
                                     classified_info: Optional[dict] = None,
                                     corroborating: List[str] = None,
                                     platform: str = "hackerone") -> str:
        """
        ä¸ºå•ä¸ªå‘ç°ç”Ÿæˆå¹³å°æäº¤æ¨¡æ¿ã€‚

        å¯¹åº” Go æºç  submission.go:BuildSubmissionView + RenderSubmissionã€‚

        Args:
            finding:          å•æ¡å‘ç°
            classified_info:  åˆ†ç±»ä¿¡æ¯ (cve_ids, attack_category, reproduce)
            corroborating:   äº¤å‰éªŒè¯å·¥å…·åˆ—è¡¨
            platform:        "hackerone" | "bugcrowd"

        Returns:
            å¹³å°æ ¼å¼çš„æäº¤æ–‡æœ¬
        """
        view = self._build_submission_view(finding, classified_info, corroborating or [])

        if platform == "bugcrowd":
            return self._render_bugcrowd_view(view)
        else:  # hackerone / intigriti
            return self._render_hackerone_view(view)

    # ---------------------------------------------------------------
    # Markdown æ¸²æŸ“ (å¯¹åº” renderer.go ToMarkdown)
    # ---------------------------------------------------------------

    def _to_markdown(self, report: PentestReport) -> str:
        lines = []

        lines.append("# Penetration Test Report\n")
        lines.append(f"**Target:** {report.target}\n")
        lines.append(f"**Objective:** {report.objective}\n")
        lines.append(f"**Date:** {report.generated_at}\n")
        lines.append("---\n")
        lines.append("")

        # æ‰§è¡Œæ‘˜è¦
        if report.executive_summary:
            lines.append("## Executive Summary\n")
            lines.append(report.executive_summary)
            lines.append("")

        # é£é™©æ‘˜è¦è¡¨
        lines.append("## Risk Summary\n")
        lines.append("| Severity | Count |")
        lines.append("|---|---|")
        lines.append(f"| Critical | {report.risk_summary.critical_count} |")
        lines.append(f"| High | {report.risk_summary.high_count} |")
        lines.append(f"| Medium | {report.risk_summary.medium_count} |")
        lines.append(f"| Low | {report.risk_summary.low_count} |")
        lines.append(f"| Info | {report.risk_summary.info_count} |")
        lines.append("")

        # å‘ç°åˆ—è¡¨
        lines.append("## Findings\n")
        for i, f in enumerate(report.findings, 1):
            sev_upper = f.severity.upper()
            lines.append(f"### {i}. [{sev_upper}] {f.title} (CVSS: {f.cvss_score:.1f})\n")
            lines.append(f.description)
            lines.append("")

            if f.evidence:
                lines.append("**Evidence:**\n")
                for e in f.evidence:
                    lines.append(f"```\n{e.content}\n```\n")
                lines.append("")

            if f.remediation:
                lines.append("**Remediation:**\n")
                lines.append(f.remediation)
                lines.append("")

            lines.append("---\n")
            lines.append("")

        # æ”»å‡»å™äº‹
        if report.attack_narrative:
            lines.append("## Attack Narrative\n")
            lines.append(report.attack_narrative)
            lines.append("")

        # ä¿®å¤è®¡åˆ’è¡¨
        lines.append("## Remediation Plan\n")
        lines.append("| Priority | Finding | Action | Effort | Impact |")
        lines.append("|---|---|---|---|---|")
        for item in report.remediation_plan:
            lines.append(f"| {item.priority} | {item.finding} | {item.action} | {item.effort} | {item.impact} |")

        # ROI footer
        if report.roi_footer:
            lines.append("")
            lines.append("---\n")
            lines.append(report.roi_footer)
            lines.append("")

        return "\n".join(lines)

    # ---------------------------------------------------------------
    # SARIF 2.1.0 æ¸²æŸ“ (å¯¹åº” sarif.go ToSARIF)
    # ---------------------------------------------------------------

    def _to_sarif(self, report: PentestReport) -> str:
        """ç”Ÿæˆ SARIF 2.1.0 JSON â€” å¯¹åº” sarif.go çš„å®Œæ•´å®ç°"""

        rules = []
        results = []
        seen_rule_ids = set()

        for f in report.findings:
            rule_id = self._sanitise_rule_id(f.title)

            if rule_id not in seen_rule_ids:
                rules.append({
                    "id": rule_id,
                    "name": f.title,
                    "shortDescription": {"text": f.title},
                    "fullDescription": {"text": f.description or f.title},
                    "help": {
                        "text": f.remediation or "See advisory for remediation.",
                        "markdown": f.remediation or "See advisory for remediation.",
                    },
                    "helpUri": self._first_reference(f.references),
                    "defaultConfiguration": {
                        "level": self._severity_to_sarif_level(f.severity),
                    },
                    "properties": {
                        "security-severity": f"{f.cvss_score:.1f}",
                        "tags": ["security", f.severity],
                    },
                })
                seen_rule_ids.add(rule_id)

            # SARIF ç»“æœ
            msg = f.title
            if f.cvss_score > 0:
                msg += f" (CVSS {f.cvss_score:.1f})"
            if f.description:
                msg += "\n\n" + f.description

            results.append({
                "ruleId": rule_id,
                "level": self._severity_to_sarif_level(f.severity),
                "message": {"text": msg},
                "properties": {
                    "cvss_score": f.cvss_score,
                    "cvss_vector": f.cvss_vector,
                },
                "locations": [{
                    "physicalLocation": {
                        "artifactLocation": {
                            "uri": self._affected_uri(f),
                        }
                    }
                }],
            })

        doc = {
            "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
            "version": "2.1.0",
            "runs": [{
                "tool": {
                    "driver": {
                        "name": "Pentest Swarm AI",
                        "informationUri": "https://github.com/Armur-Ai/Pentest-Swarm-AI",
                        "version": "0.2",
                        "rules": rules,
                    }
                },
                "results": results,
                "automationDetails": {
                    "inferenceId": report.id or "unknown"
                },
            }]
        }

        return json.dumps(doc, indent=2)

    def _sanitise_rule_id(self, title: str) -> str:
        """
        ä»æ ‡é¢˜ç”Ÿæˆç¨³å®šçš„ SARIF rule IDã€‚
        å¯¹åº” Go sanitiseRuleID(): ASCII-alphanumeric + hyphen, max 50 chars.
        """
        out = []
        prev_hyphen = False

        for ch in title:
            if 'A' <= ch <= 'Z':
                out.append(ch.lower())
                prev_hyphen = False
            elif ('a' <= ch <= 'z') or ('0' <= ch <= '9'):
                out.append(ch)
                prev_hyphen = False
            else:
                if not prev_hyphen and out:
                    out.append('-')
                    prev_hyphen = True

        # å»é™¤å°¾éƒ¨è¿å­—ç¬¦
        while out and out[-1] == '-':
            out.pop()

        result = ''.join(out)
        if len(result) > 50:
            result = result[:50]
        if not result:
            return "pentest-finding"

        return f"pentestswarm/{result}"

    @staticmethod
    def _severity_to_sarif_level(severity: str) -> str:
        """ä¸¥é‡ç¨‹åº¦åˆ° SARIF çº§åˆ«æ˜ å°„"""
        if severity in ("critical", "high"):
            return "error"
        elif severity == "medium":
            return "warning"
        else:
            return "note"

    @staticmethod
    def _first_reference(references: List[str]) -> str:
        for r in references:
            if r:
                return r
        return ""

    @staticmethod
    def _affected_uri(finding: ReportFinding) -> str:
        for comp in finding.affected_components:
            if comp:
                return comp
        return "unknown"

    # ---------------------------------------------------------------
    # Bugcrowd æäº¤æ¨¡æ¿ (å¯¹åº” templates/bugcrowd.md.tmpl)
    # ---------------------------------------------------------------------------

    def _to_bugcrowd(self, report: PentestReport) -> str:
        """ç”Ÿæˆ Bugcrowd å¹³å°æäº¤çš„æ±‡æ€»æŠ¥å‘Š"""
        parts = []

        if report.findings:
            for f in report.findings:
                view = self._build_submission_view(f, platform="bugcrowd")
                parts.append(self._render_bugcrowd_view(view))
                parts.append("")
                parts.append("---\n")
                parts.append("")
        return "\n".join(parts)

    # ---------------------------------------------------------------
    # HackerOne æäº¤æ¨¡æ¿ (å¯¹åº” templates/hackerone.md.tmpl)
    # ---------------------------------------------------------------

    def _to_hackerone(self, report: PentestReport) -> str:
        """ç”Ÿæˆ HackerOne å¹³å°æäº¤çš„æ±‡æ€»æŠ¥å‘Š"""
        parts = []

        if report.findings:
            for f in report.findings:
                view = self._build_submission_view(f, platform="hackerone")
                parts.append(self._render_hackerone_view(view))
                parts.append("")
                parts.append("---\n")
                parts.append("")
        return "\n".join(parts)

    # ---------------------------------------------------------------
    # æäº¤è§†å›¾æ¨¡å‹ (å¯¹åº” submission.go SubmissionView + BuildSubmissionView)
    # ---------------------------------------------------------------

    def _build_submission_view(self, finding: ReportFinding,
                               classified_info: Optional[dict] = None,
                               corroborating: List[str] = None) -> dict:
        """å°† ReportFinding æŠ˜å ä¸ºæäº¤æ¨¡æ¿éœ€è¦çš„è§†å›¾æ¨¡å‹"""
        affected = ""
        for c in finding.affected_components:
            if c:
                affected = c
                break
        if not affected:
            affected = "unknown"

        # ä¸¥é‡æ€§é¦–å­—æ¯å¤§å†™
        sev_display = finding.severity.capitalize() if finding.severity else "Informational"

        view = {
            "title": finding.title,
            "target": affected,
            "severity": sev_display,
            "cvss_score": finding.cvss_score,
            "cvss_vector": finding.cvss_vector,
            "cve_ids": finding.cve_ids,
            "evidence": finding.evidence,
            "corroborating_tools": corroborating or [],
        }

        # Summary / Impact / Remediation å¸¦é»˜è®¤å›é€€
        view["summary"] = finding.description or f"Automated scanner detected a vulnerability on {affected}."
        view["impact"] = self._infer_impact(finding.severity)
        view["remediation"] = finding.remediation or (
            "Apply vendor patch / disable affected feature / sanitize input per vendor guidance."
        )

        if classified_info:
            view.setdefault("cve_ids", []).extend(classified_info.get("cve_ids", []))
            view["attack_category"] = classified_info.get("attack_category", "")
            reproduce = classified_info.get("reproduce")
            if reproduce:
                if isinstance(reproduce, dict):
                    view["reproduce_command"] = reproduce.get("command", "")
                    view["reproduce_http_request"] = reproduce.get("http_request", "")
                    view["reproduce_expected_indicator"] = reproduce.get("expected_indicator", "")

        return view

    @staticmethod
    def _infer_impact(severity: str) -> str:
        """æ ¹æ®ä¸¥é‡ç¨‹åº¦æ¨æ–­å½±å“æè¿°ï¼ˆå¯¹åº” submission.go inferImpactï¼‰"""
        mapping = {
            "critical": (
                "Critical. An unauthenticated remote attacker can likely achieve full compromise of the asset."
            ),
            "high": (
                "High. An attacker can likely obtain sensitive data, elevate privileges, or disrupt service."
            ),
            "medium": (
                "Medium. Exploitable, but requires some preconditions (authenticated access, user interaction, "
                "or chained with another finding)."
            ),
            "low": "Low. Minor information disclosure or hardening gap.",
        }
        return mapping.get(severity, "Informational. No direct security impact; included for situational awareness.")

    def _render_hackerone_view(self, view: dict) -> str:
        """æ¸²æŸ“ HackerOne æäº¤æ¨¡æ¿ï¼ˆå¯¹åº” templates/hackerone.md.tmplï¼‰"""
        parts = []

        parts.append("## Summary\n")
        parts.append(view["summary"] + "\n")

        # é‡ç°æ­¥éª¤
        parts.append("## Steps to Reproduce\n")
        if view.get("reproduce_command"):
            parts.append("")
            parts.append("```sh")
            parts.append(view["reproduce_command"])
            parts.append("```\n")
        if view.get("reproduce_http_request"):
            parts.append("")
            parts.append("```http")
            parts.append(view["reproduce_http_request"])
            parts.append("```\n")

        indicator = view.get("reproduce_expected_indicator", "")
        if indicator:
            parts.append(f"\nThe response contains `{indicator}`, which confirms the vulnerability.")

        parts.append("")

        # è¯æ®
        evidence = view.get("evidence", [])
        if evidence:
            parts.append("### Evidence\n")
            for ev in evidence:
                ts = ev.timestamp if hasattr(ev, "timestamp") else ""
                desc = ev.description if hasattr(ev, "description") else ""
                parts.append(f"- **{ev.type}** ({ts}){' â€” ' + desc if desc else ''}")
            parts.append("")

        parts.append("## Impact\n")
        parts.append(view["impact"] + "\n")

        parts.append("## Recommendation\n")
        parts.append(view["remediation"] + "\n")

        parts.append("## Severity\n")
        cvss_str = f"CVSS {view['cvss_score']:.1f}"
        if view.get("cvss_vector"):
            cvss_str += f" (`{view['cvss_vector']}`)"
        parts.append(f"**{view['severity']}**\n")

        # CVE å…³è”
        cves = view.get("cve_ids", [])
        if cves:
            parts.append("\n## Related CVEs\n")
            for cve in cves:
                parts.append(f"- [{cve}](https://nvd.nist.gov/vuln/detail/{cve})")

        # äº¤å‰éªŒè¯å·¥å…·
        tools = view.get("corroborating_tools", [])
        if tools:
            parts.append("\n## Verified by\n")
            for t in tools:
                parts.append(f"- {t}")

        parts.append("\n---\n")
        parts.append(
            "*Filed by Pentest Swarm AI. If this is a false positive, reply with `[FP]` "
            "and the classifier will suppress this pattern in your future scans.*"
        )

        return "\n".join(parts)

    def _render_bugcrowd_view(self, view: dict) -> str:
        """æ¸²æŸ“ Bugcrowd æäº¤æ¨¡æ¿ï¼ˆå¯¹åº” templates/bugcrowd.md.tmplï¼‰"""
        parts = []

        parts.append("### Vulnerability Details\n")
        parts.append(f"- **Title:** {view['title']}")
        parts.append(f"- **Severity (VRT):** {view['severity']} Â· CVSS {view['cvss_score']:.1f}")
        parts.append(f"- **Target:** {view['target']}")
        if view.get("attack_category"):
            parts.append(f"- **Category:** {view['attack_category']}")

        parts.append("")
        parts.append("### Description\n")
        parts.append(view["summary"] + "\n")

        parts.append("### Steps to Reproduce\n")
        if view.get("reproduce_command"):
            parts.append("")
            parts.append("```sh")
            parts.append(view["reproduce_command"])
            parts.append("```\n")
        elif view.get("reproduce_http_request"):
            parts.append("")
            parts.append("```http")
            parts.append(view["reproduce_http_request"])
            parts.append("```\n")
        else:
            parts.append("\n1. See evidence attachments.\n")

        parts.append("\n### Proof of Concept / Impact\n")
        parts.append(view["impact"] + "\n")

        parts.append("\n### Suggested Remediation\n")
        parts.append(view["remediation"] + "\n")

        cves = view.get("cve_ids", [])
        if cves:
            parts.append("\n### References\n")
            for cve in cves:
                parts.append(f"- {cve} â€” https://nvd.nist.gov/vuln/detail/{cve}")

        # äº¤å‰éªŒè¯å·¥å…·
        tools = view.get("corroborating_tools", [])
        if tools:
            parts.append("\n---\n")
            cross_validated = ", ".join(tools)
            parts.append(f"*Generated by Pentest Swarm AI. Cross-validated by: {cross_validated}.*")
        else:
            parts.append("\n---\n")
            parts.append("*Generated by Pentest Swarm AI. Single-tool finding.*")

        return "\n".join(parts)

    # ---------------------------------------------------------------
    # HTML æ¸²æŸ“ (å¯¹åº” renderer.go ToHTML)
    # ---------------------------------------------------------------

    @staticmethod
    def _html_wrap(md_content: str, target: str) -> str:
        """å°† Markdown åŒ…è£…ä¸ºæš—è‰²ä¸»é¢˜ HTML"""
        return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Pentest Report â€” {target}</title>
<style>
  body {{ font-family: -apple-system, system-ui, sans-serif; background: #0a0a0f; color: #e0e0e0; max-width: 900px; margin: 0 auto; padding: 2rem; line-height: 1.6; }}
  h1 {{ color: #fff; border-bottom: 2px solid #333; padding-bottom: 0.5rem; }}
  h2 {{ color: #60a5fa; margin-top: 2rem; }}
  h3 {{ color: #f59e0b; }}
  table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
  th, td {{ border: 1px solid #333; padding: 0.5rem 1rem; text-align: left; }}
  th {{ background: #1a1a2e; color: #60a5fa; }}
  code, pre {{ background: #1a1a2e; padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.9rem; }}
  pre {{ padding: 1rem; overflow-x: auto; border: 1px solid #333; }}
  hr {{ border: none; border-top: 1px solid #333; margin: 2rem 0; }}
  .severity-critical {{ color: #ef4444; font-weight: bold; }}
  .severity-high {{ color: #f97316; font-weight: bold; }}
  .severity-medium {{ color: #eab308; }}
  .severity-low {{ color: #22c55e; }}
</style>
</head>
<body>
<pre style="white-space: pre-wrap;">{md_content}</pre>
</body>
</html>'''

    @staticmethod
    def _report_to_dict(report: PentestReport) -> dict:
        """å°†æŠ¥å‘Šåºåˆ—åŒ–ä¸ºå­—å…¸ï¼ˆç”¨äº JSON è¾“å‡ºï¼‰"""
        findings = []
        for f in report.findings:
            ev_list = []
            for e in f.evidence:
                ev_list.append({
                    "type": e.type,
                    "content": e.content,
                    "timestamp": e.timestamp,
                    "description": e.description,
                })
            findings.append({
                "id": f.id,
                "title": f.title,
                "severity": f.severity,
                "cvss_score": f.cvss_score,
                "cvss_vector": f.cvss_vector,
                "description": f.description,
                "evidence": ev_list,
                "remediation": f.remediation,
                "affected_compoçúèø>b ?L³Bİ‡*=|Ş&®Ó°½T%q³W/…3j•÷Tò·1Ã$ˆy\ü¡ıñ8ÈIÜ;–¿B(ÛNÊêS<9òËS]©l¯RİÑRjcúxx¾‰j¨ï¸ÇE˜æÖ%‹†C‡Y­ææ<-ÄñuDâS˜çÎV°Ûco±	IÔ3bdòÃÇNé³ Ü•[j¤Ävók¬£×èÒ›l;ÚL\ŸM£6/çPmN¼Ä`]ûíùaÒŞƒBÓìd *Ğ“‰¤ú è>Z­Yõšÿû.Á•HQÛ2®ÜïFM’©«Ï)gaïä²;*2‡“…ˆ,¼çoĞÇ$ø§¨Ç-Œ¸1YCL4îÒO–EáÛ+ù]ñ„€ëóI_eNË!dÄÅ€ú{‹a×ùt©‹¯hK$&…h”×œ„^-Öú‚¿Ä–ÕİÌm„ÌÉ*öVÖ	w´kçÀ’QÊpÛ úU6MÊ€×ºæº†5
E”Úª^q¢<Tò{•à‰¢Ô0úñ¥Ô‹F½¸KiÓZüÖñuRƒN$©¨i`»q%Oéò@w)¢ó“+¢®ÜTVÏĞ(„V:àrLºÜéÁ|eè(–Ğ¿
®fLéß½'ÈˆnA·{¹¿æ±¦·ª8Ç_>[âèum—!²}â¯Êı’Àô¥Kä‘K\¸„JfÀŠ$õ¡zÁd\¡Uë‚ì½6oÛ"Ÿ	UÍ»±-fù¿ãL¿eä0íOùkÇ´v’ğnËÚåØO¥©¨3¾ïçìQ4v5ƒµ¥¼Pj?³ã‘`U[-e |jÉñ5—­pìÙüËæ"kíğĞÑ¢+lh\™Ìxä›{({ÙBØTÓ7sŠ\ÆnÓà‘¦Á² ºÒLœÃ/ÁÄ#rcŒM{n¿…p”%I
/Ä²6À‘`ŞfCgôÀ±OâlK¡Fƒo.‚‹ÕjîKyÕ—Ó‰DÀQÊ=
˜¾+<¶å°Šİ‚Ùqév¾—+Km¦UU§¸Ã©8“y>†gT;Y!òŸW¿kûâ}À±r>Á b£®‹:Ç¥.M?·$2ú7\bSÖgJ÷~3`Ïÿ!ı£®*«Û€Ã¹Ü3›»&~ÄÊwõ,·å¤¶ê;ŞÚyÔoâø•Z×-H[-g^º6 )hy³ù­ÂÎGñç>diËkÖ$~e»oótSôazCk³cBæolqGº4†Ò6;&X=ÛL$íxt¯öy õ·(ZÔ«tcÌ˜:w<S…wÔà/’¯oÆë[6OBp';ÃN‹*3ÍƒÀt«MşÄå›—¼¹¯Â<2€Ä¯ş7=¿…p”%I
/±‚x#;)ºîTG"{[hÕ±ŒLû|Â¢`©àˆDZ*MáãPNyÇ¡n°ïÒ£›ÄŞ±°Ôøz«r@N…°n;•q'Ç·É—†qÙ†<HÏÑ›x¹tË½=uª ¼Ü¡fœrĞEŞ}Ï}æwÁVæª2{P|Q²ë–
÷ğøÔÄ'H¬|Œã>*;º6ÿÓ¿¬y¼8{…BrîYÆ…¤>ÊÄ©©U7Àˆò·1Ã$ˆyŒN¿0.¬I&pó?Êêş·Ë´Ög²ÕvR££ğ4Ry0]0÷ÿƒEÃâEç*pR¸…ü¥cÕˆOYeZdˆ£Q‡E¶P`¢OT€c/òN¥ÆòLVhR¥¨’„0âA–Œ¶9D¥`†wÍ¥¯rWï™V³EIşÜ×}'3 SèÜ)j–)Ö´´D³IÇ DL„×JŞ°Gšå- vğƒiç#.G1w«İòfÑ,çF²óÂ{µX¸¡“ ,
U”æÿ_¤&Øqõ.fuYQ,Õ=#û6èEZ^ĞîrXçÖ5ıjÿÛzı"³‘ÚLŒs”RøB¿	°šÅÓ<'t”ÀvPYÄ›ª}±eN*IìÇùªÉªA]ÜÈ¥ÒYµ	‡&~{š!äì46å5y”cÖ>ä¨DæMåÇ±Ÿ 5ßT>Ò+±¨º—.Ğ_¦jû7"“æu€˜l!s«WV°G9ĞŸÎ©PÓÂ`³¯È‚áäÜÓúñf9õƒ’‹ÌF©kâæ‹×$36M¾@všÔX³Ò…<¯—øgÓ)ÇĞ–]–G™Æï-IškC(Šµ’Q)/ÆmSñf9õƒ’xëÎq¨c3Rœu«@µçãâ¬­/B‡°Äw‹ôÊ"½óÁŸ,·Ş¨.LîF*&Qøëİı@å
"Á×÷…¾Jš å2öËLä¶¿=bqÙIUîû~Nz3Í_ešÃ¨ñIiDÛ"Ÿ	UÍÎ—¿Ç¥éW%ÂeŠˆJ¿"G¹lP¼ğÁûNß û¹„ËHp—äË›òq†L5"RÃhĞ“÷$è[ìÂkƒËe^ÒÔ"“-”¬ûCPœaIır6I»9ºêäõæÂ(ä‹ko}~+uEÌÖÌ×.Ct.”Ì8ä=®ŞX‰Äè/<íxt¯öy õâ§ÅÆÄÓnİô\Ğ÷âÅF¡ºDº*WQê¤¡g!ºïàB®( Ä^K&]Gë%©ÜGhò¦¨†²¦É_.äÚĞLÇ.í€Ùğó	¤á¤ğ3$ÈüXj1½)¹ÌJpT³º¦ş¿®Ë[U7•e°ß”ÅËï÷“òıÕ°—È9×”é©á<µ7MÚaÕ*QÊ=w:2Ãw,E=_…G?‰?µf³÷®.ÌOÈGák‰¸®l\ÔŸş(®jæ)Şò¸2É"¼ì@I=Öÿ}+äÊuÖí†Š¦4ÍAps‰ªñd‘±Ø'èò`1:72§M¿YÿÇÒ”0Ò:{÷ÒæğÁ\4h¿…£I÷G(öÀá$
fX][€Œ7i©˜ıÚ‹Ø³[´›a“Ç°:ÔàGP>Ø¾{‘›£#AŒ_Xõˆ*M8=?;9³ƒøˆ‡	"¶òÍ–+dm­w T¡óÛ>'¹ú"ı;	şIMõhª…°¬;8k/eMœ¨:÷2ÔìÉãû… wØE“:$ˆp/vd•ü0š¥ÓÜiB²
†s­íõÄ÷Íº\â¼€’„]Ò´Åˆmƒè45ÇuVñôÔ7\.øaÙË‘°àŸœğ†y91z¾7/„Nˆô2( š¥ÓÜiB²
í;‘´©ÔjCÑ>Úôî…&=	Fé%m1­ìŞ¹7ª¨‡äğ"órüÈŞoœğö…Púmå¿ÃåôçÊ³ïW’ÉÈék¨IRÑ»ËÂîøØ¡^>›X¾XÆ[ªˆ{M*¾Â•®Ê |1‡¡4Çs©¢õ^*ÃöY	ÿÊÛØ&âB6oÙÍƒÑrŸÙ«}¿B•›èDG|×ÁøÇüy¨{‘8óÉÿdG) AĞ¾¢&ş@ $†‡DCßLêòrÑ|¬ìàŞ‘Ïßk3ÇÔNÀá$
fX][pc'â¦ZSröës-ÈPÛ Ôã!`¸‘5úÕ­ù‹Áûê¹}“¨1!›zàü
šøeï‰=Ñ$S-b äf‘íxt¯öy õø#¾„Qœ:U}HN’ã¸0™Ô½‡ZÙ1·Ëg¸%Á{l=üÕkdë> Bh€"<âü4u½á=Qê6ÙæĞKHbPdëùÏ›N‰@Müˆ»Ş‘¨ß\½Øƒkƒ€‚ğõWXàû	?¿4b§Lï'øzÅTj…Ou‹ó3DƒÖ^’XU“}2§M¿YÿÇÒ/ï~aâ# (Ö{3îPgŞÖ µDÎ®…Àá$
fX][pY8İVõCÆÔ
ıyÀD©%CÏÈ¿põG6êìu/Í#AŒ_Xõˆ*STÂ%¹V®ôi­Æ‰ë˜2d÷¼¯W&ñpğx”‹§÷ØÈ·áİİ×	yòÏxÏ!J¬ıl:!Ç*ë†ŒVê$ğµN#BŒSşZ¥a\¬,&÷AØiCt´­Ø¥ÄÀ¢áóÍ†d––MX6<2\¸ŸÊw,v´¶»ÄŸÊ?^CÇÃò™Y  ÀÎ{CökÉ(7Í$T"#4\·†zh³É!”[ˆ!¸·q`ğ\Q0~a‰n@Û{^K<P•ƒkt€?È'¶Ftæ™<ûßÛñp+³[œ?{l=üÕk}ãÄ
Z	XˆÅÂX»HÎ½T–WeKHbPdëùÏ¹Hõ9¿ŸÇÆ5%´~Yf£ôğsÊ›âÙB]« Şác_N?©fköİƒSh†)ÌmRéØ1Õ®*¯$-åæØK§{bèIÒpñÆ¬ã4ÊŠ¦É“BF^òÃÇNé³ fM¨­U‡½±(ÈÊMdg‘Àò–Æ•óP8  ìü©ò·1Ã$ˆyÓ¤7Tmœb Îm1¸[ ~!Kº £_3´‹¹»töîû»…ºÙÂ„øØÊæÄg ´6¼Ÿó;›=w6BDtÌz¥4;x¡0ƒµ¡fä™? ®û“§çäŒbµ¶Ô^ÿy‘€·ö@£G!}mK/¿}ÈFy¬f‚Ö°dRÅñæãí}mZğæ]>kkUí‰˜ÇßÈîÆÓ™­¿T ÄÄõ-Hümº¦E9=òeæŒö (PcñzX©l’â²âäÌ;¦AñéôK˜¤!/mğá“Âú«Ì7s™^c@l4o'mßoİ­Ôv°$å2P=4ıÅ0WdŸtiù8'ÅBĞ
«8â7À–ô?©=ó…y™ÂµvÌxÉc,{e¤·†ÕïÖ,IååÅ„çm{‹äDµºğñ ÿæ¶qFl‹0mRŠÍÖ§1?ÒIÂbôajSú,hØÔ:@`Ï¶rVT¸	£zr„´Ô²®ıúY$Vd‡šûxq*a=£{^fÛG(š #¾ûúÓs\‘ã©ÁØ/‚Ş3³-~F&åé{°‘ú T‰ÓÊóK‰fÙuv!ß†Ús,ˆU’õG»Ú5ÀoËÕ5–¢ Ï˜Ù46ŸÂwóİ #çÔnÙê+¯¸§üÏÙCÓŠn•3*‹²ĞÏxlvá‹•œ z¾QQÃoÀ³ÉÎÕyC€vë¸¿ñ»„rïÔ‹‹hKÍ*