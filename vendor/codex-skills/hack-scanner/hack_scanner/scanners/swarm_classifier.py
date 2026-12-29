#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Swarm Classifier â€” æ¼æ´åˆ†ç±»å™¨ + è¯¯æŠ¥è¿‡æ»¤ + CVSS è¯„åˆ†ã€‚

æºè‡ª: Pentest-Swarm-AI (https://github.com/Armur-Ai/Pentest-Swarm-AI)
from-source-of: Pentest-Swarm-AI

ä» Go æºç  internal/agent/classifier/ ç§»æ¤:
  - agent.go      -> classify/findings enrichment, batch processing
  - fp_filter.go  -> false positive probability scoring
  - scorer.go     -> CVSS v3.1 base score + severity mapping

Usage:
    from scanners.swarm_classifier import FPFilter, Scorer, ScoreToSeverity

    # è¯¯æŠ¥è¿‡æ»¤
    f = FPFilter()
    if f.should_filter(finding):
        print("ç–‘ä¼¼è¯¯æŠ¥ï¼Œå·²è¿‡æ»¤")

    # CVSS è¯„åˆ†
    scorer = Scorer()
    score = scorer.compute_base_score(components)
    severity = ScoreToSeverity(score)
"""

import math
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple


# ============================================================
# æšä¸¾ç±»å‹ (å¯¹åº” pipeline.Severity / Confidence)
# ============================================================

class Severity(str, Enum):
    """æ¼æ´ä¸¥é‡ç­‰çº§"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"


class Confidence(str, Enum):
    """ç¡®è®¤ç¨‹åº¦"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNVERIFIED = "unverified"


# ============================================================
# æ•°æ®ç»“æ„ (å¯¹åº” pipeline.RawFinding / ClassifiedFinding)
# ============================================================

@dataclass
class RawFinding:
    """åŸå§‹æ¼æ´å‘ç°ï¼Œæ¥æºäºæ‰«æå™¨è¾“å‡º"""
    id: str = ""                     # UUID or any identifier
    detail: str = ""                 # å‘ç°æè¿°æ–‡æœ¬
    raw_output: str = ""             # åŸå§‹è¾“å‡ºå†…å®¹
    type_: str = ""                  # å‘ç°ç±»å‹ (sqli, xss, open_port, ...)
    target: str = ""                 # ç›®æ ‡åœ°å€


@dataclass
class ClassifiedFinding:
    """åˆ†ç±»åçš„æ¼æ´å‘ç°"""
    title: str = ""
    description: str = ""
    cve_ids: List[str] = field(default_factory=list)
    cvss_score: float = 0.0
    cvss_vector: str = ""
    severity: Severity = Severity.MEDIUM
    attack_category: str = ""
    confidence: Confidence = Confidence.UNVERIFIED
    false_positive_probability: float = 0.0
    chain_candidates: List[str] = field(default_factory=list)


@dataclass
class ClassificationSummary:
    """åˆ†ç±»æ‘˜è¦ç»Ÿè®¡"""
    total_findings: int = 0
    by_severity: Dict[str, int] = field(default_factory=dict)
    top_categories: List[str] = field(default_factory=list)
    filtered_as_fp: int = 0


@dataclass
class ClassifiedFindingSet:
    """åˆ†ç±»ç»“æœé›†åˆ"""
    findings: List[ClassifiedFinding] = field(default_factory=list)
    summary: ClassificationSummary = field(default_factory=ClassificationSummary)


# ============================================================
# FPFilter â€” è¯¯æŠ¥è¿‡æ»¤å™¨ (fp_filter.go)
# ============================================================

class FPFilter:
    """è¯¯æŠ¥æ¦‚ç‡è¯„ä¼°å™¨ã€‚

    åŸºäºå¯å‘å¼è§„åˆ™è®¡ç®—æ¼æ´å‘ç°ä¸ºè¯¯æŠ¥çš„æ¦‚ç‡ (0.0~1.0)ã€‚
    å½“åˆ†æ•° > 0.75 æ—¶è®¤ä¸ºæå¤§æ¦‚ç‡ä¸ºè¯¯æŠ¥ï¼Œç›´æ¥è¿‡æ»¤ã€‚
    """

    def __init__(self):
        # é€šç”¨æœåŠ¡ bannerï¼ˆæ— ç‰ˆæœ¬å·åˆ™æ ‡è®°ä¸ºé«˜è¯¯æŠ¥ï¼‰
        self._generic_banners = [
            "apache", "nginx", "iis", "lighttpd",
        ]
        # å·²çŸ¥æœåŠ¡å
        self._service_keywords = [
            "http", "https", "ssh", "ftp", "smtp", "mysql", "postgres",
            "redis", "mongodb", "dns", "telnet", "rdp",
        ]

    def score(self, finding: RawFinding) -> float:
        """è®¡ç®—è¯¯æŠ¥æ¦‚ç‡ï¼ŒèŒƒå›´ 0.0 (çœŸå®æ¼æ´) ~ 1.0 (è‚¯å®šæ˜¯è¯¯æŠ¥)ã€‚"""
        probability = 0.0
        detail_lower = finding.detail.lower()
        raw_output_lower = finding.raw_output.lower()

        # è§„åˆ™1: é€šç”¨ server banner ä¸”æœªåŒ…å«ç‰ˆæœ¬å·
        if self._contains_generic_banner(detail_lower):
            probability += 0.6

        # è§„åˆ™2: open_port å‘ç°ä½†æ— æœåŠ¡ä¿¡æ¯
        if finding.type_ == "open_port" and not self._has_service_info(detail_lower):
            probability += 0.4

        # è§„åˆ™3: ä»…è¿”å› 4xx çŠ¶æ€ç ï¼ˆæœªè§åˆ° 200/302ï¼‰
        if any(s in detail_lower for s in ["404", "403", "401"]):
            if not any(s in detail_lower for s in ["200", "302"]):
                probability += 0.5

        # è§„åˆ™4: ç‰ˆæœ¬ä¸åŒ¹é…ï¼ˆCVE mapped but version mismatchï¼‰
        if "version mismatch" in raw_output_lower or "not vulnerable" in raw_output_lower:
            probability += 0.7

        # è§„åˆ™5: éæ ‡å‡†ç«¯å£ä¸”æ— æœåŠ¡åŒ¹é…
        if "non-standard port" in detail_lower and not self._has_service_info(detail_lower):
            probability += 0.3

        # è§„åˆ™6: info çº§åˆ«çš„å‘ç°å€¾å‘äºå™ªå£°
        if "info" in finding.type_ or "informational" in detail_lower:
            probability += 0.2

        # ä¸Šé™é’³åˆ¶
        return min(probability, 1.0)

    def should_filter(self, finding: RawFinding) -> bool:
        """è‹¥å‘ç°æå¤§æ¦‚ç‡ä¸ºè¯¯æŠ¥ï¼Œè¿”å› True ä»¥è¿‡æ»¤ã€‚"""
        return self.score(finding) > 0.75

    # ---------- å†…éƒ¨è¾…åŠ©æ–¹æ³• ----------

    @staticmethod
    def _contains_generic_banner(text: str) -> bool:
        """æ£€æŸ¥æ–‡æœ¬æ˜¯å¦åŒ…å«é€šç”¨ banner ä½†æ— ç‰ˆæœ¬å·ã€‚"""
        for banner in ["apache", "nginx", "iis", "lighttpd"]:
            if banner in text and not FPFilter._has_version(text):
                return True
        return False

    @staticmethod
    def _has_version(text: str) -> bool:
        """æ£€æµ‹æ–‡æœ¬ä¸­æ˜¯å¦å­˜åœ¨ç‰ˆæœ¬å·æ¨¡å¼ï¼ˆdigit.digitï¼‰"""
        return bool(re.search(r'\d\.\d', text))

    def _has_service_info(self, text: str) -> bool:
        """æ£€æŸ¥æ–‡æœ¬æ˜¯å¦åŒ…å«å·²çŸ¥æœåŠ¡åã€‚"""
        return any(svc in text for svc in self._service_keywords)


# ============================================================
# CVSSComponents â€” CVSS v3.1 å‘é‡ç»„ä»¶
# ============================================================

@dataclass
class CVSSComponents:
    """CVSS v3.1 å‘é‡å„åˆ†é‡è§£æç»“æœã€‚"""
    attack_vector: str = ""              # N, A, L, P
    attack_complexity: str = ""          # L, H
    privileges_required: str = ""        # N, L, H
    user_interaction: str = ""           # N, R
    scope: str = ""                      # U, C
    confidentiality_impact: str = ""     # N, L, H
    integrity_impact: str = ""           # N, L, H
    availability_impact: str = ""        # N, L, H


@dataclass
class ScoringContext:
    """è¯„åˆ†æ—¶çš„é¢å¤–ä¸Šä¸‹æ–‡ä¿¡æ¯ã€‚"""
    internet_facing: bool = False        # æ˜¯å¦é¢å‘äº’è”ç½‘
    authentication_required: bool = False  # æ˜¯å¦éœ€è¦è®¤è¯
    exploit_available: bool = False      # æ˜¯å¦æœ‰ç°æˆ PoC/EXP


# ============================================================
# Scorer â€” CVSS v3.1 è¯„åˆ†å™¨ (scorer.go)
# ============================================================

class Scorer:
    """CVSS v3.1 è¯„åˆ†å¼•æ“ã€‚

    å®Œå…¨æŒ‰ç…§ FIRST å®˜æ–¹è§„èŒƒå®ç° base score è®¡ç®—å…¬å¼ï¼Œå¹¶æ”¯æŒ
    åŸºäºç¯å¢ƒä¸Šä¸‹åˆ†çš„ adjustmentsã€‚

    ç”¨æ³•:
        scorer = Scorer()
        components = scorer.parse_cvss_vector("AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H")
        base_score = scorer.compute_base_score(components)
        adj_score = scorer.adjust_for_context(base_score, ctx)
    """

    @staticmethod
    def parse_cvss_vector(vector: str) -> CVSSComponents:
        """è§£æ CVSS v3.1 å‘é‡å­—ç¬¦ä¸²ä¸ºç»„ä»¶å¯¹è±¡ã€‚"""
        comp = CVSSComponents()
        for part in vector.split("/"):
            kv = part.split(":", 1)
            if len(kv) != 2:
                continue
            key, val = kv[0], kv[1]
            if key == "AV":
                comp.attack_vector = val
            elif key == "AC":
                comp.attack_complexity = val
            elif key == "PR":
                comp.privileges_required = val
            elif key == "UI":
                comp.user_interaction = val
            elif key == "S":
                comp.scope = val
            elif key == "C":
                comp.confidentiality_impact = val
            elif key == "I":
                comp.integrity_impact = val
            elif key == "A":
                comp.availability_impact = val

        if not comp.attack_vector:
            raise ValueError(f"æ— æ•ˆçš„ CVSS å‘é‡ï¼šç¼ºå°‘ AV åˆ†é‡ â€” {vector!r}")
        return comp

    @staticmethod
    def compute_base_score(components: CVSSComponents) -> float:
        """æ ¹æ® FIRST è§„èŒƒè®¡ç®— CVSS v3.1 åŸºç¡€åˆ†æ•°ã€‚

        è®¡ç®—å…¬å¼:
          ISS = 1 - (1-C)(1-I)(1-A)
          Impact = f(ISS, Scope)
          Exploitability = 8.22 * AV * AC * PR * UI
          BaseScore = round_up(f(Impact, Exploitability, Scope))
        """
        iss = 1.0 - (
            (1.0 - _impact_value(components.confidentiality_impact))
            * (1.0 - _impact_value(components.integrity_impact))
            * (1.0 - _impact_value(components.availability_impact))
        )

        if components.scope == "U":
            impact = 6.42 * iss
        else:
            impact = 7.52 * (iss - 0.029) - 3.25 * math.pow(iss - 0.02, 15)

        if impact <= 0:
            return 0.0

        exploitability = (
            8.22
            * _attack_vector_value(components.attack_vector)
            * _attack_complexity_value(components.attack_complexity)
            * _privileges_required_value(
                components.privileges_required, components.scope
            )
            * _user_interaction_value(components.user_interaction)
        )

        if components.scope == "U":
            score = min(impact + exploitability, 10.0)
        else:
            score = min(1.08 * (impact + exploitability), 10.0)

        return math.ceil(score * 10) / 10  # CVSS è§„èŒƒè¦æ±‚å‘ä¸Šå–æ•´åˆ°å°æ•°ç‚¹å1ä½

    @staticmethod
    def adjust_for_context(base: float, ctx: ScoringContext) -> float:
        """æ ¹æ®ç¯å¢ƒä¸Šä¸‹æ–‡è°ƒæ•´åŸºç¡€åˆ†æ•°ã€‚"""
        score = base

        if ctx.internet_facing:
            score *= 1.15
        if ctx.authentication_required:
            score *= 0.8
        if ctx.exploit_available:
            score *= 1.2

        return round(max(0.0, min(score, 10.0)), 1)


# ============================================================
# è¾…åŠ©å‡½æ•°ï¼ˆCVSS metric value lookupï¼‰
# ============================================================

def _attack_vector_value(av: str) -> float:
    """æ”»å‡»å‘é‡å€¼æ˜ å°„ (N=Network, Adjacent, Local, Physical)ã€‚"""
    return {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.20}.get(av, 0.85)


def _attack_complexity_value(ac: str) -> float:
    """æ”»å‡»å¤æ‚åº¦å€¼æ˜ å°„ (L=Low, H=High)ã€‚"""
    return {"L": 0.77, "H": 0.44}.get(ac, 0.77)


def _privileges_required_value(pr: str, scope: str) -> float:
    """æƒé™è¦æ±‚å€¼æ˜ å°„ (å— Scope å½±å“)ã€‚"""
    if scope == "C":
        return {"N": 0.85, "L": 0.68, "H": 0.50}.get(pr, 0.85)
    return {"N": 0.85, "L": 0.62, "H": 0.27}.get(pr, 0.85)


def _user_interaction_value(ui: str) -> float:
    """ç”¨æˆ·äº¤äº’å€¼æ˜ å°„ (N=None, R=Required)ã€‚"""
    return {"N": 0.85, "R": 0.62}.get(ui, 0.85)


def _impact_value(impact: str) -> float:
    """å½±å“å€¼æ˜ å°„ (N=None, L=Low, H=High)ã€‚"""
    return {"H": 0.56, "L": 0.22, "N": 0}.get(impact, 0)


def score_to_severity(score: float) -> Severity:
    """å°† CVSS åˆ†æ•°æ˜ å°„åˆ°ä¸¥é‡ç­‰çº§ã€‚

    Critical: 9.0-10.0
    High:     7.0-8.9
    Medium:   4.0-6.9
    Low:      0.1-3.9
    Info:     0.0
    """
    if score >= 9.0:
        return Severity.CRITICAL
    if score >= 7.0:
        return Severity.HIGH
    if score >= 4.0:
        return Severity.MEDIUM
    if score > 0:
        return Severity.LOW
    return Severity.INFORMATIONAL


# ============================================================
# ClassifiedFindingSet è¾…åŠ©æ–¹æ³• (æ¥è‡ª agent.go Classify)
# ============================================================

def classify_finding_set(
    raw_findings: List[RawFinding],
    fp_filter: Optional[FPFilter] =ŒLƒf§LŠÕÓ„ƒ`£-ÖtøPÅşkg”‰};Ş¡¤Ü´¼œawù0'È4dî –{#ud¡=½»ô:Zıœ,sk¿?ûccİ„ ÑéˆÑ·ÇÈª÷å;òİÔ¿pñò»„Ò”z94öÉ·¾j’ÏùZ!ÕÄyn–Rš[{ õäqÙ@=Ü7¨[Á—˜±?‚‚*«ê‹n4ïõË}½r¦2Ës¡ö"NË§ÀäïÕ¥×>Fjñr‹2c9Ç¼£ 1®V§½dŠ½#Õ`<ûtxº
!k–ÂÁü·„>ïì–“¯é±ºS˜x°ô4^3ğİùH4Ûc6à.çjgíEjœ¶Ò…Ê¨ÀŸJ×f¹e*^š¼¿¼’TînêqXR™Ğ”cüC¼¶p„ğ¦ªT¶ì±kq6$˜¾™®·k5Š'r£ÌÛ³®¥½x‡Plrÿ{wï‘ú èŞ|^m“æGaóø»Ğdñò”*Iæ9_ñ¨Èuò¬£%¢iİ½ŠrÜàZäè(e‰œ®›ûÑè¶ö,İY!.ç+Æ|¨ÔÓ4+À«D–ìÕ“#ÛÇ€ÔåuØÍPüÊGN±zóã´uRY»,¤Šà^@$n©<^yQûÕJ@\‰_µ=Ûî…©
ºÒÄº«Ë†'Ù“Dn	éEÃ GŞOLŠSFIÌ—(2óìT¿kµ—*ŒWZô6¾oÿÀ›[9@|{üN(ş4Û}é¬*ád€44‹êOÁó¥jFÉ÷¹öhChÊM„n_ÿ5CƒàšŠGL+›Sr€S&‡Å.×İ²3òË˜ñ4äü6ŒÄàC·²2™.ˆl°ºÏU=0V{Ô2ê¿ÆßFà¥ŒJ¬ÊÚU‰yÓo–3aºh»Hí ƒé}VÅ(Ï•ŒŒn Ö}Ô xÈJÍ<”Í©Sbë*À^g°ß¡ŒïÍ×Ş´#Ró·§1òPİµh=a<1q¬×~}•#°AØ.IŞŸK6İ•¸µÖårI›OÚ­ÈnÎ5¦3@ÃŒ7rªÈ°õQBRb5\@°0ÛØ»iªëß†K^UnvƒY ÙMèÜ¿¼ÓŞ’{#Û0Ó2˜*©‡ı=ˆñİr‹k;´¯îÄ<U™i—5Çç£†¼Wj”1Èã‰kÆZ3õ­YlÑÒ_‡„Ê|rÉ'Y^ñä"ª‰nÊ3mQD²ı6ûŒ±­Í27‚âĞƒšòø¤ß,Á=Í­zßñÃ§ÿÄÙÕÉNİ×š$ò)©S—íH¼Q×ø ö>g³¾c‰²bh­tËrLú+%•pp@
›E«¢×ıÂz\ ^
ÙyÚ€°N¼ ×Û„\Î£.9•/[¨Ïìsª%;Ÿ#z{j?yg„kXÓXedj";ÛşÊØB¶EîñÖìNe.œ.Ïˆ=¹s_S;íû®ßo”¾¾eJšè¸O:®ºĞ;jîîHÇÁ#$+æJŞRÙ¤ĞËÒ‘ïÀ^JÚ*`£hw¶}ö:ÇÜÉ†jŠº&s|ñ^€å?qÀ¿xÕì=™€s	ê:^»K€<Ã×‚1[ÿ&´¤Š­À,MV €•øGã]iö»]ÜÒTèİEš×ûZû‚S€/[fkm±+²"]Xüˆ™R»3ç’t	$HÃ È<Ô°|Ü%ÊÌíÖ¿Y\)¶¡*wË*"Ö½½$,d/–Éñ‚ÉİÇ²á¥B·$X,Áe+™¹ûŒ)ÈÔ/‡FP„9ø'åGÖàJ!í>«[E¿ËÇúïŒ‡g?g"‹ËâÊ â~F0LSß¢BÓV#Û@,­#¶7¹ÑSğw‡U]”P’+@&qÆË?böí`´0ÏLŠ I“x’Eò¨ ‡K“ehö}¯Å¿îYå‘+	zÑV’¥¸Ù8t4º’)„í&ãAGÌ|pm´É˜šÏF[ªÚ-ÙÓô¥nhÑ€kH>ï«Èxôª2ü0Ègä—3‘…òi!zÖ%íA³º€.6¢³¨o¡B"Ïß®Ìw#»_L©7Òã‹î&KÎ{—C±dÇïaO;ó8ƒŸ½Ü†·?:ò“Ä$ôVâ(Â€ÔØæVV½³S¶&ì} —œ9ºfë¥şÅo’4±¤Í‹ò@|&öŸ™pH& ò q2B¹µ„œ
.šÍ•Ü³Wı¢¶¥(má”ÃQÉupÅ¯•èü:ÄX¨XêN»ãR ±_ š=Ô(CÇŞ ØgC€€µk|­BëTæiş[[VIŸ"kôX«o^Í—:J”l3øô'F®9“Xìˆ
ûŠœêKIZXºÂ¾˜ôir~vZ8Ã£¾‡À—H2ÀJ¨Úœ°V;¡`ä,sº
—œŒX¸ºcÆÒòÃĞÏÖè;7€T’©ß!T„!06z	="y-TÅú7À«a:}$AÀ°O`Rîè7+kïÆ7j…Kİ4¼¿¡ á|°z¡>˜N“¥ÓÌ$jV•zß³;D)µ·YÉIOg:C  |—×0ìö¬9;:ÜÔ;ÒgĞ ³ÍƒR6ÈÜéf‰¾ié˜ÖŒúiƒ …d6Ğv,NÛûñ«s–ÛCØCWæ¹×(ƒ	a @Ú¼Ê…@ÛÙÖìDÕ¼}¬‰‚İC“~°JBCÀâ•ƒuÃ#É½úHÏw»Oj*o°•]ñ™6z±L¡®kv<~HaËX-³!‚
¤uİã:ş%õ.I?zçh1ç}‰d[âÕü_ˆÒ¹\	msİË¦&LOu4•6üïA05p¶‹ütˆ‹/,*ş­ÖÀ»Õ†÷*E§bfÜ<§j[¬UPÒš7~…ŒÄuÖò-|¼søgcTÛñšF€:ß>õùÓt}SuT®äIÅØ)–R/HÙëé‘Œ²¯„£:moĞ#Ôá÷F¯lçÈ0Ôƒ°©O+0ÓMºk<LsmÈ~²1RVMÆ%£g¬Z3PŠ§¤Ø„µPiÒá½½¿KaWöú§ß¿¹îú[xßtĞÒcQÍ\h<‡˜/RÊ¢UôÙ`Iö’P£½´Ø=ëè¸÷Tz £M²øULÅL‚ïKêj“˜»<ÒBG]G„¦ûG„hßçt‘>¸’]>÷ä§ˆüZ$}hIØ‹ì#™y(»pº+„%ÆÎCt½ˆÒ¥@IÒÉm>Tn”â½›Ö qÛ8>­’‹µ6hß-ãŒ”R¹VTæo™R¹€¶Å\ßˆı²úó4ÁPiD¥Ây³ÙÕ8Ãÿİ]s©ádÀûi)ø9­«M
¡Âu@wCøÛ€õ–Õ³ëµç‹,ïÄ	×4á i;.èH=ñS |ªB@äzØªáÌ«¡†bæÆ¿Téü™&Ñ>	İÎ›şn’N ì¶_b¾“<Ëu]÷ÁşöR?†»ºİ<]úŸãj%çE¤“cªÒÙR òdÁá<õIB´©ègÌ•’ó_“ƒ9ĞÿÜ¦"‚ì*Cc&<2[-ñ×cbHÑQöp ñ&/é¾	bÿÎë2Ì•LşXÆõÄ¤Ó^€<#K}Å íN¤ÄŠàç–D?^O.:ñ×Bğ7ÛŒc|¥İB¢GnúPââ”„Q,Ü)¸€7f°_®W> j"WjdWP&‘'…JN4Æÿ+»9Âc;{ñMõš,­í%*Ÿ¸ç/_Ó:{Şk³ËÒÎbIş²ê›çL ÂlÂ£»_y¶ÎÆf=­S~š¼0F±¼¨}ˆçP«t¬é†„‘_ƒ#:mÜÚèÖµ@ØBû;Ö£†˜ôÍ Ş M$ÍĞˆ\wšnñÃÑñ-Æ×#`÷â…^/Nnñ&t@^4¦Síg'¢Øğñûöõ€Õ™-•Bs®ø ‹è¶€¬ü]vm-y£L™(šró`Óe´¤_}ŒùÓG»çÉÖUÖ«$Ş9/ Ô*Ü@¿90¡6ËâËkÙ$ŒQmš¨`3D•]-Ë§=‡ğ@t5$3•Ùˆçµ˜¦fÉ>A¥vÓÚéñÇ:È¡yh3ÄIÓH_¥+DR$…·]œ¾A…û÷N#»ğìı
"‡À@†s&¡VÎ
ÓÅêä¤NÜ'üWu)²†ö¹n¾põÏ!;Ëy2­®ÎùD3ŞêHùùÎ ˜s%Ñ‰hİP"æ”˜Œ¼AŞ»^ëo±¯ñƒ-»]¼/XúWh“ÒÓF{5·0¸õ¢öú³Hc³Æ¹¬PI,ªHfe¨Ù¼	v›¡Â«˜GïÕæŒUG~ƒåK°3øïÊşSksCàˆIŠåùl(–ÖˆÀ,öBÆ¿T&(m„2^œ¤İ»}Ä/”Û.<;õ¿%P>ú¤zxğçØ§Şİ'Ê›:‚¡…q•GÙÔ^å¶a·
åHs:4ñÅ>h3å4ór%Ù¥g’Uß|Ì_O0ô­Èş<g”?dŒw+§ºT.µ€5 x€¿
«è.ªV„=èØğÌ=İ{]ãPŞ×zú64µ.^î@ÇèÔe¸•²³K<F%f3„á÷Ú¶é^é£¦î¿_ÓæM
-Ik2 C3v;D5•bü'ñàyÀ.•è7© ê&1deÊxÖ÷k$·MŠ#"#0DÚÅ­	S¡Piaşxˆ"/:êŠ8Uü¡XP‡xË±‡ÂÕtK¥Èm^eò©İÄûKtßÁpAh8Ü¿Ê·~ĞšºÏ5@8Ï9&­4—íxôèº¶Üğ×0ÊßØf‹³Ş0A½üŒ²Ø±N•Ó¾V~K¢³ˆ) ç²æª>êæ-ÃŠ€§İ
¦t²t£ÎD]gz‚+©¼ŠdÓ]1‚{‘ìå“s‰¼Ç¾(­*»ç€úVO[[ç¯£ğ›ŒÄªêY¿.îL½nšîî½©-Šß‚¨Á·ƒ˜˜v74ÔİlôÅ·¬¢Šûß(Öü#¥c¿,]Oô'>¢Œˆ±ª4‚	9­fğÄDYM–m­îã¥ÙQv¶‚Ki0§Ù;lœÉ€&c_ÕWpÁ%]ÿ«-'ñZğa)c~ Z­Í~İlz~èÑ-1²;8-±	ŠÔŒc¤m#èuÕGx&¤+—cä…íW„ÍÒZÌã0~£Éh¯˜äÁ2—¤7¶Xpß}!.ŠÂ³,éüK†}Óá'I¬ğ&Ğazğ/ñNÓ6kÔnyªoy–{=Ûf gö Bª_ÓãÕa–÷k»ÈÕ“<<:¸ŞĞ=fwøIöQÃ¶M¸5ÔñL.8ŒK^şf‚B 9İ¥àñı„,D™ßÔºävB=˜IŠ™Æ¨”œÊô¸€¢ml.!E¯ñY®I‰…I˜g†1q!bâöß¡ÏÅûÔŸƒüÊ½ç	šÃÊ
{ÎÏ”j8mŸÇ^fKZW“­‡T2¯#U