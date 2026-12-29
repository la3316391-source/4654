---
name: recon-sector-expansion
description: ä¸­æ–‡è§¦å‘ï¼šè¡Œä¸šæ‰¹é‡æ‰©å±•ã€æ‰¾åŒç±»ç›®æ ‡ ï½œ Multi-sector batch domain expansion â€” identify
  untested/under-tested sectors, generate candidate company domains (national
  chains, franchises, regionals), filter against existing test coverage, probe
  alive domains, and run the full testing pipeline across 20+ new targets in a
  single session. Complements per-sector recon-* skills by telling you WHICH
  sectors to expand into next.
version: 1.1.0
revision_date: 2026-07-25
license: MIT
category: redteam
tags:
  - recon
  - sector
  - expansion
  - redteam
---

# RECON-SECTOR-EXPANSION â€” Batch Discovery Across Untapped Sectors

## When to Use

Use within authorized engagements to **expand coverage into fresh sectors** â€” not dig deeper into a single known target, but find and test 20+ new company domains across 5-10 different sectors. Target list must be from authorized scope. Batch expansion is for scoped programs, not indiscriminate scraping.

**Signals:**
- "Discover 20 more domains in non-regulated sectors"
- "We need to expand coverage; what haven't we tested?"
- "Find fresh targets outside the usual sectors"

## The Sector Expansion Workflow

### Phase 1 â€” Coverage Audit

Before discovering new targets, know what's already been tested:

```bash
# 1. Check existing target list
ALL_TARGETS="${OUTPUT_DIR:-./output}/sector-expansion/all_targets.txt"
ALL_MASSIVE="${OUTPUT_DIR:-./output}/sector-expansion/all_massive.txt"

# Extract all domains from both files
grep -ohE '[a-zA-Z0-9][a-zA-Z0-9.-]*\.[a-z]{2,}' "$ALL_TARGETS" "$ALL_MASSIVE" | sort -u > /tmp/targets_deduped.txt
echo "Already tested: $(wc -l < /tmp/targets_deduped.txt) domains"

# 2. Check what findings files exist
ls "${OUTPUT_DIR:-./output}"/sector-expansion/*_findings.md 2>/dev/null | wc -l

# 3. Identify which sectors have been covered by inspecting findings files
# Check for sector-specific keywords
for sector in "dentist" "dental" "gym" "fitness" "baker" "auto_body" "carpet" "laundry" "daycare" "pest" "tree" "pet"; do
  count=$(grep -l "$sector" "${OUTPUT_DIR:-./output}"/sector-expansion/*_findings*.md 2>/dev/null | wc -l)
  echo "Sector '$sector': $count findings files"
done
```

### Phase 2a â€” Source 1: crt.sh Certificate Transparency (Preferred for Local Business Sectors)

For **local service sectors** (roofing, landscaping, plumbing, pool services, HVAC) where no national chains exist, **crt.sh is the primary discovery source**. These businesses often have descriptive domain names like `[name][SECTOR_EXAMPLE]` or `[city][SECTOR_EXAMPLE]`.

#### crt.sh Query Pattern

Use simple sector keywords with the HTML output mode (JSON API returns 502/503 on broad queries):

```bash
QUERY="roofing"
curl -s --max-time 40 --connect-timeout 10 \
  "https://crt.sh/?q=${QUERY}&excluded=expired&dedup=Y" \
  -H 'User-Agent: Mozilla/5.0' 2>/dev/null | \
  grep -oE '>[A-Za-z0-9][A-Za-z0-9.-]*\.com<' | \
  sed 's/^>//;s/<$//' | \
  sort -u >> /tmp/all_crt_domains.txt
```

**Parameters explained:**
- `&excluded=expired` â€” only current certificates
- `&dedup=Y` â€” deduplicate certificates
- `-oE` regex â€” BusyBox-compatible (no `-P` flag available)
- No `&output=json` â€” JSON API is unreliable for broad queries

#### Sector Keyword Catalog

Query ALL these sectors to gather candidates:

```bash
SECTORS="roofing landscaping pestcontrol dentist dentist fitness \
cleaningservice movingcompany photography vetclinic realtor hvac \
treeservice lawncare plumbing poolcleaning windowcleaning petsalon \
barbershop daycare carpetcleaning handyman lawfirm concrete \
autorepair petgrooming autobody remodeling"
for sector in $SECTORS; do
  curl -s --max-time 40 --connect-timeout 10 "https://crt.sh/?q=${sector}&excluded=expired&dedup=Y" \
    -H 'User-Agent: Mozilla/5.0' 2>/dev/null | \
    grep -oE '>[A-Za-z0-9][A-Za-z0-9.-]*\.com<' | \
    sed 's/^>//;s/<$//' >> /tmp/all_crt_domains.txt
  sleep 2  # avoid rate limiting
done
```

#### Filtering Noise from crt.sh Results

crt.sh returns many subdomains and infrastructure hosts. Strip these patterns:

```python
import re

# Common noise patterns from crt.sh
skip_patterns = [
    '^autodiscover\\.', '^vpn\\.', '^api\\.', '^mail\\.', '^remote\\.',
    '^webmail\\.', '^crm\\.', '^ftp\\.', '^test\\.', '^dev\\.',
    '^exchange', '^hostmaster', '^owa\\.', '^smtp\\.',
    # Generic placeholder domains
    'roofingcompany\\.com$', 'landscapingcompany\\.com$', 'vetclinic\\.com$',
]
```

Then associate domains with sectors by matching their name:

```python
SECTOR_KEYWORDS = {
    'roofing': ['roofing', 'roof', 'roofer'],
    'landscaping': ['landscaping', 'landscape', 'lawn'],
    'hvac': ['hvac', 'heating', 'cooling', 'air'],
    'dental': ['dentist', 'dental'],
    'pest-control': ['pest', 'mosquito'],
    'daycare': ['daycare'],
    'legal': ['lawfirm', 'lawfirm'],
    'fitness': ['gym', 'fitness'],
    'auto-repair': ['autorepair', 'auto', 'collision'],
    'cleaning': ['cleaning', 'maid'],
    'veterinary': ['vet', 'pet'],
    'pool-services': ['pool', 'spa'],
}
```

#### Noise Subdomain Filtering

When using grep on crt.sh HTML output, you'll get entries from large hosting providers. Exclude:
- `autodiscover.*`, `vpn.*`, `api.*`, `mail.*`, `remote.*` â€” infrastructure
- `.*\.hvacrightnow\.com`, `.*\.hvacbrain\.com` â€” SaaS platforms (not actual targets)
- `.*\.theroofingprofessor\.com`, `.*\.bakerroofing\.com` â€” large org subdomains
- `.*\.singaporepools\.com`, `.*\.devsingaporepools\.com` â€” non-US

Piping through `grep -v` with exclusion patterns before dedup saves time.

### Phase 2b â€” Source 2: Google / Manual (Preferred for National Chains)

For sectors dominated by **national/regional chains** (dental, gyms, bakeries, auto body), use Google searches because chain domain names rarely contain sector keywords:

| Sector | How to Find Candidates | Example Chains |
|--------|----------------------|----------------|
| Dental chains | Google "top dental chains USA" | Aspen Dental, Gentle Dental, Coast Dental, DentalWorks, Heartland Dental, Pacific Dental |
| Gym/fitness | Google "largest fitness chains USA" | F45, Barry's, CrossFit, Gold's Gym, 24 Hour Fitness, LA Fitness, OrangeTheory |
| Bakery chains | Google "largest bakery chains USA" | Cinnabon, Crumbl, Insomnia Cookies, Sprinkles, Nothing Bundt Cakes |
| Auto body/collision | Google "auto body repair chains USA" | ABRA, Caliber, Gerber, Service King, Fix Auto, Sterling, Crash Champions |
| Carpet cleaning | Google "carpet cleaning companies USA" | Chem-Dry, ServPro, Stanley Steemer, Rainbow International, Heaven's Best |
| Laundry services | Google "laundry delivery service USA" | Poplin, Rinse, Washlava, LaundryHeap |
| Daycare/childcare | Google "largest daycare chains USA" | Bright Horizons, KinderCare, Goddard, Primrose, Children of America |
| Pet grooming | Google "pet grooming chains USA" | Petco, PetSmart, Camp Bow Wow, Dogtopia |
| Pest control | Google "pest control companies USA" | Terminix, Orkin, Ehrlich, Bulwark, Arrow |
| Tree services | Google "tree service companies USA" | Davey, SavATree, Arbor Care, Bartlett |

### Phase 3 â€” Batch Alive-Check (Curl Probe)

Once you have 50-60 candidate domains, filter against already-tested domains, then quick-check HTTP:

```bash
# Filter against known targets
grep -v -f /tmp/targets_deduped.txt /tmp/candidates.txt | sort -u > /tmp/fresh_candidates.txt

# Quick alive check with curl (serial, ~2.5 min for 60 targets)
echo "=== Checking all candidates with curl ==="
for domain in $(cat /tmp/fresh_candidates.txt); do
  code=$(curl -sk -o /dev/null -w '%{http_code}' --connect-timeout 5 --max-time 8 "https://${domain}" 2>/dev/null)
  echo "$domain => $code"
done > /tmp/curl_alive.txt

# Extract alive domains (anything not 000/timeout)
grep -v "=> 000" /tmp/curl_alive.txt | grep -v "^$" | cut -d' ' -f1 > /tmp/alive_domains.txt
echo "Alive: $(wc -l < /tmp/alive_domains.txt) / $(wc -l < /tmp/fresh_candidates.txt) candidates"
```

### Phase 4 â€” Full Testing Pipeline

Then run the full 6-step pipeline on alive domains. The most efficient approach at scale (20+ targets) is a Python batch script:

```python
#!/usr/bin/env python3
"""Batch test targets: httpx â†’ WP REST â†’ CORS â†’ XMLRPC â†’ ports"""
import subprocess, json, sys, os, re, time

OUTPUT_DIR = os.environ.get("OUTPUT_DIR", "./output") + "/sector-expansion"

def run(cmd, timeout=15):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return f"TIMEOUT ({timeout}s)"
    except Exception as ex:
        return f"ERROR: {ex}"

def test_domain(domain, sector):
    findings = {"domain": domain, "sector": sector, "wp": False, "wp_users": 0,
                "cors_reflected": False, "xmlrpc_open": False}
    
    # STEP 1: httpx probe
    r = run(f"httpx -sc -title -tech-detect -server -no-color -u https://{domain} -timeout 10")
    findings["http"] = r.strip()
    
    # STEP 2: WordPress REST API check (3 paths)
    for path in ["/wp-json/wp/v2/users", "/wp-json/", "/?rest_route=/wp/v2/users"]:
        r = run(f'curl -sk -o /dev/null -w "%{{http_code}}" --max-time 10 --connect-timeout 10 "https://{domain}{path}"')
        if r in ["200"]:
            findings["wp_rest_status"] = f"{path} => HTTP {r}"
            findings["wp"] = True
            # Enumerate users
            user_resp = run(f'curl -sk --max-time 10 --connect-timeout 10 "https://{domain}{path}"', timeout=12)
            try:
                users = json.loads(user_resp)
                if isinstance(users, list):
                    findings["wp_users"] = len(users)
                    findings["wp_users_list"] = [u.get("name","") for u in users]
            except:
                pass
            break
    
    # Fallback: check page source for WP markers
    if not findings["wp"]:
        r = run(f'curl -sk --max-time 10 --connect-timeout 10 "https://{domain}"', timeout=12)
        if "/wp-content/" in r or "/wp-includes/" in r:
            findings["wp"] = True
    
    # STEP 3: CORS test
    target_url = f"https://{domain}/wp-json/wp/v2/users" if findings["wp"] else f"https://{domain}/"
    r = run(f'curl -sk -H "Origin: https://evil.com" -D- --max-time 10 --connect-timeout 10 "{target_url}" | grep -i access-control', timeout=12)
    if "Access-Control-Allow-Origin" in r:
        findings["cors_reflected"] = True
        findings["cors_credentialed"] = "Access-Control-Allow-Credentials" in r
    
    # STEP 4: XMLRPC check
    r = run(f'curl -sk -o /dev/null -w "%{{http_code}}" --max-time 10 --connect-timeout 10 -X POST "https://{domain}/xmlrpc.php"', timeout=12)
    findings["xmlrpc_open"] = (r.strip() == "200")
    
    # STEP 5: Port scan (top 20)
    r = run(f'nmap --top-ports 20 -T4 --open -n {domain}', timeout=120)
    ports = [line.split('/')[0] for line in r.split('\n') if re.search(r'^\d+/tcp\s+open', line)]
    findings["ports"] = ports
    
    # Severity calculation
    score = sum([findings["wp"], bool(findings["wp_users"] > 0), findings["cors_reflected"], findings["xmlrpc_open"]])
    findings["vuln"] = "HIGH" if score >= 3 else ("MEDIUM" if score >= 2 else ("LOW" if score >= 1 else "NONE"))
    
    return findings

# Usage
domains = {"[TARGET_1]": "dental", "[TARGET_2]": "gym_fitness", ...}
for domain, sector in domains.items():
    f = test_domain(domain, sector)
    # Write findings.md
    content = f"""## {domain}
| Field | Value |
|-------|-------|
| HTTP | {f['http'][:200]} |
| WordPress | {'Yes' if f['wp'] else 'No'}, users: {f['wp_users']} |
| CORS | {'Reflected' + (' WITH CREDENTIALS' if f.get('cors_credentialed') else '') if f['cors_reflected'] else 'Not reflected'} |
| XMLRPC | {'Open' if f['xmlrpc_open'] else 'Closed'} |
| Ports | {', '.join(f['ports']) if f['ports'] else 'none found'} |
| Sector | {sector} |
| Vuln | {f['vuln']} |
"""
    with open(f"{OUTPUT_DIR}/{domain}_findings.md", 'w') as out:
        out.write(content)
```

### Phase 5 â€” Results Analysis

Review findings for these high-signal patterns:

| Pattern | How to Spot | Severity |
|---------|------------|----------|
| **Credentialled CORS** | `AccgØ¢IÅ2•iéÆXéuü×şøKn/Vğ¶0¢œ„ lV3^Àæ^@ĞÀ\Í ¤»Ø†e¯6†’Ô¤W3§,ægÓîàjrU)ÔRÆªÃjRÛ Î‘°ò‚Ø‹‚·hŒ,mµäÿGÄæâƒúùÒcÇë¸“ßÉô$7P¯ñæ!ıšÒWxÉÙ4ÇK”ôqgNå£#‹AßDİ¢¤ ïoµŒ£'wù˜§Šú¥RÌ=c]\ƒqP(¥/†«{/ù+Ôo`ñíÊ1|J¢­½â|¡g¨‡Û‡Ÿñ7”}ĞÁ&Š+6?¯şRÃe¸Öí5üü±Û!Xõ0áüíĞC7}šŸM’xŞä¤ñv‚’§®¿ŠoäÀOÓ¾Ip¤®ê°Œò¯½Öï¸•c‘¶4H+¾ùz¶-^H9-/ONş†~?‘*ğBQ+ âA¨°
O üázº~dkÎ!8Ö•œ–º´Q-PÎb­!ÌŸæîÅŒËj¶	¤¢íæ‰/(TOásMHØÚ/®ÈKéîÿ ­(qÉÛá§]ŠDÍç`)NØ·âS£ÒÆëpúam‡ÖªŒîHf?íæªYÇªãƒ§JëX³6Ì‰¤õ˜DI{/`'h¨:¡/J(l\ı{låÑWŒ—í09ÿ¿4çĞÏ_I¼q¬³İ„­j„ç‹s›^xåÃµm~>VŸÇ[s½»…Ó#ôüéS<è‘u.fÓœ	w‰^>|\±<­|O1jæ(æA–áA[Ç«·¿Â|¿Í4…ó¼¼ €ç:YóÃ!–…şƒ_ÜşÃôG(Šúh"Y“ÀLï¥{{<†.àƒ_k‡?eQ±‰`T·.*˜h9ğ&¢ââSÂÎŠÌuc*&Ò¯;ùóÇCòÙ]ÁlĞâûvĞÔzü[+ü¦‡5o Ã69DÙÃL{×|î¥áoïŒ2ˆ¼ÜE†¦ ‹ qß\€ßãßïO¿|Ùu_¿Blx$±´yİ­À<ÎÕğBû¾ßCdLÄô»‰}Å‹ín².ÈCQ!½ˆtï^<¬Ö¥\Bè “ñ;vÜ€ÿô=I bİWiMñç¾²$Í¨ºš^WöD_‘É—1şnG+Oá™Ô‹ Kƒ)5–”6ÆÊ­1T5Â‘T˜A8¦^-uåÜ›¤RIF,]»Ÿ•è÷=¬j5hò§Ö*ÔùÎ÷xããN¹ÿÛò.zÂJ#áR={Pû{¥O
¯$V6¾+§0Qáic'ÌOpaS¿;|€w&½=Q>¼ÀŒìê¨ñ–°Å	ëÁiÍá£¨Ê!±kV±ÕG1ª¡],ÌøZa0oÏo?edÎÎ¯€`ğ¾KH â·³‚ò)Ö§@Ãa¸¬huµnÿ<#gÖÿ:âaŠ[¤Ú
’f	cŒ„¹aÅº!w½¢&Ñu<ÍÕ~šY˜ÖúŒ£>YV$šW0lW`ô¶<¥M69­÷èı#³É¸†ãAºEô’®WŞ¹XÑªÍº°C
SC‡J]cV‡~É (ŠD6Ü?peİ=®n@ÿÛnğ8ãHÿ”D^É
™vªUŠtg#rÓºTÕ9ÍÍÔ¿×S³9—ËUš÷:,¬•o¥Ìà}m›8—:])ªáø®._Ê›ÉGĞ[æÚÚßI|–ü)ıª\Ó5hy!%‰m²e¤2¶v½¼‚hİŠŞkE^ğOÖcøy¤r©(Aà¼/SAÁ‹õÛj|wŒ·x“!âéôWR·Š®Œ©ÖzhnK×xc_ÒˆÄ9hg¶ï—;ÙUìl4 í92l@îQí–QÎğèâKDLìßk	ø/9Ç%¿åWjbj'$”ÂªãËu"ün¸) ^8v¨˜û µÃ“®Å›’²Ê/lŠ±àÜ
úX1élUêmı ÆÎd‡:®8ÜHtEısŒÜŸ±Äâ¼Äw½ft,„Í$¨;›cûŸ›‡àíK,1p5vWAùê7c»¸ùÕt¨V—Hht­Ä^D8¦<’‰e¼Ü{¯ó·,†]ó´E×Ü¸ã8 ×ÿ—ÙHÔ#u¼#¥—üƒK1ÊâDk$ãŞØùàúÏèF…¤ÀEZ …&İaùLDpV´gPÍÌÉ½åõ€˜cOUÍ@÷5HKOp}Óû]‘P€ò!è	¨;§H/Œe)cÖ=Õ“F"CZŠ§mxïšà=8~.¶qŸÈÉ^t3måğSzIGİ»u±Å¶H[ ·Óu&ï0 ÷;ä¿ëí†ûòØÖqM›0ãrõ5QB6¨EA5êmxøDƒ¢Ëà³4âçîXcg¬ïÊ¨Qiè¾Ì)§”Aç'¥œ
q;E^òcptç­$0if	Í­?Ó¶µ‰7˜m¢¤âÙuçå(¸÷ŒÉ1ÙÔMÇ,û’f±'V}×¶ÁœvÜ©Ûû·¶í;FÂmabŸ‹mû"·¶Q§«0VV´Ø1~‚]óÏZX‰Ú2
‰"5!áDR-¹ªCÃ$¾ªnÖåL‹ÓZ[jCwZl)’QY¶ŒõQe6¬(òd{ÕoÚ}¡ ,¼’Ã­š(«E6´¸ık|H´ÂÅ°R&PÕpCØIW›šËlÃµ×„—òXÔï€<—x‘c/¡à“¤¨8Ñª.äCŠkŠåh"¤ü°ˆˆH¸¯SK@¡yï6˜¦Êíe½Ø†¤–ËâÛå@#ªşgg“UóbT–i¢"<Å…¤ƒÀıbÜã8ÇÆ0£´™!(­¡ˆR ™[F™"yBÏyK‘ÍYÅÏ	·KÙ]yå³iÛ8ÖŸ"=,H#¡Î´†‚GÅ”é!Ú„kÆa?„ÅfÍÍÉ]Ä*é0E½ƒ7(IQD×Æñ×¶G¿’œt»˜ ÜÒ›æ¿j?Pö^Æd”¸‹}Îô‚4fB§SCâÛªãÉkßÙÊBwÉÎ41)¼ºÔ§B±æù	Üªª$AHkPıÜëBpœ˜ÑEı{ĞsÓæ$ŞHBk¦ˆCH$ÕÍ !wÙîL~õAÄQcƒö¡ú$€O "·›BE)B“óÎë¹—d3¼ÅÆ„ô;¾36ˆ‰(Z³	\my$ºš¬9Âg^,¡oöÿ²ÊÌÈ‘|
CÓ%”¨âÖÕ-^9g&fú…}Q pMDh"XÀ¡A4'M‡Æµ²q³äæÅ¦OµNşÕŞ‰\×|NÓDıĞ§CLÒ?]„x›˜KXt¸İ×u±d˜Ø½ÚúäÄ¬7kğ“¾çf­S¥Ú6Ÿ•&¡ØĞX5¸ŒáòíF5q	¿*lµ•^ÉiWt!ü¼ƒ‘BG1ÛÑì7±ò©°
-o‰MÏ‚¨^œ5mí|+(Ë—ÎOa‚Hfa;8^”^Ëp]GFÓ²kº•…)JyŠİ3“Ğ®„Bc²÷´˜¢È¦›‰° N  ®/#çÿ¸Æ¢ "ŞšCó˜lv¼õû´<ãõİ·œ^îGM@ŞÉÑ¼ì<£Ö$W*[¶úª)sGˆ¢–Øät«–&fpö4wàb+§}`÷c·D}\ûãØÜñûtìw”M<ŞÊ4yUR\4Á‘ß2Y»_mò’áH¶¨—7¶}æH*§*Dö×²”ÔnÇıÅé«Oßàô^ÌAËvæĞ/ËF†PÍØäêÈ p¡Wúf~Œ–ìù0áO%µªDrß²%ñx}:…ú´¾°¥	îaKb90s‰‚‚wœ¤"Búw0áıŸÿ
µÚ˜`Glli'cTuGO`lä~¡`ØñáâaÃ˜c~Ù,¬EÎpewœÉçF¨ÓãíZRÎÇ`Éñ¼=,è1“¥³«„ş°¹5®5ÕÙÒÒt@•9è˜œúdKÌšâ2u

Â¢…Šcæ0'ŸvJ»'É‡”\Ê7L	È3Î&<áşîOT½ŞÖeïîø°OŒqcŠ<>ÈZt†i‡NàGª`êÜ,£ÒMÌR$c¦G-£[eKVÜDr‘…5,ÌÁ˜PZ¤"òjùõdå˜
(Ş2÷VÙp%fßÁÄöç©‡åg2>sü¼QzÂË…cVô%1Ú3»ë_ÛÕı‰™Òzk*rŸ”q¾,óü¥>tÙ=Ÿ
l©BRØ@ƒFB¹ä‚Kéö¾aÉRèDå‡A­×Ü‘bC“4¹_6tˆÄ»~Ÿ+åãÕØ/¿Ê¿{şÄ­šTR^Múµl,!ê¬=Ù:™1—œ¥!f:¡2½rJ•#Œ»wÆ=4xş‘rÜ¡O÷‡où­d<xê	WzÓVŸ|¯Bh2Kt—l²×ÅZ@/Cx 8uH¤¼äD%êĞ ©ı¦l~SÊ¥e	_\Ğ™éYıÄó>¾´TÊ„§æ;Z/•à¬Lm‡-ÁqÂ¥ê]—ğ}ï˜âlÃc˜ğ˜[¶Œî‹m—Çù>.váöòï65U»¶0ì^~Â÷HŒ£bn+Ú ôğáÔºìØ%êüüeÒ%>Y2•x’KZà× †‰ ÀéÊ#W§–ÈT±Å%¼‹—2UP`e(Z (¯ hÊœ¯ĞÖ?8Fİ|4e¹9w*‚2$¯Šnd©cúQrËYM?ñjÒ!º•.}àG7—ø¨,JÃ&2£Ä¦@ÎÿÂß‘İ
	ä…Ñ'›šùnš˜7Wa‹PŒzî8ÍÃoXM=Ùó‚ÉQş3    †x¨¨·˜¹i—ªº»¸»ºª·¬¦À¸Œ°°·{º»‡z
Ëg™V™e‹vš¨ª‰š¨¬¨ªÇ{È©È»¹¬¨švª¸Ìˆš˜ŠwšiIjš¨ššÉÊº«ªÌ¼ 
¼»«ÉÊª‹ºº«ª˜ˆ¨yˆš˜‰¨¨©Š¹šÊ™ºªÊª†zª ˜™Êˆ™™ªi               	       ˜     ‡Š«
   ‡ª ÀÀ   †©¬ËÌ  Àw™ÊÌË v˜š
ªœv˜©«¼Ê °v˜ÊË  Ìw¸  À ÀÊ
                             áøì”ÙÖ‚dÍc>A(C˜£Cû§ı»×¤²Î°xæz‘µíòít`neq¤õ„1/–è=LÀ}LÉ<¸çï-óf&~ö­®ËŞ<5˜°Ëı¬n.ıâ’‰«Éÿùø6ÕÄuóbWLoPÃ8Õñ–ƒS-A¸O¦/'áĞG‹™ëm¦)Æ£†š:f‡¡hS—‘yÀ£&ädÌÃoRÆêˆù{[SSØø™|ÿô`”¨DÃ4´)İÔài)¤—AĞ^MÅÃ°F3åKA.Æ„ªšl¶=oßv‚ì|3Ÿ¯îšÊ40†r3Å¶ò…—M­…1N	Öš2Q…Œ*La(UkêÜÉ—È]Cde(4bJ242…—äLã‹ÉK§fÀ_M5a0ÜÛQó¸58Ãp|£V(KšIEÕBi.Ù¡zß4<V£b[FÚô…Ú]ÒÑ/a=Š4Ì#'cßÊ+06:a­Åô¨ìÁ©K¡BæwAöXDCP†ÂÅ…P&9¥Iå)”„2¶ÆN©tÂtI8%:‰zB¶%qUò|ŞmˆÄ!¯&{©x¡jŠÁæ¶.•-ÛNş$ş{7»àß7ÿ²}ÿYß(ßy}ôÛøº.Hë»ç’í|æy©ßÎwÃ	U{Şõ¿	ô„ ®ğvã£4rÀŠ9\X} ~m`v(ÉM—ƒ3Æ1ñCWÜ/¨ïğ—]ñàW¿îbjJêğŸFÈdZß÷’T¡a|‘f¤Ò{+2;É08ëå^iü•ƒbB.^M£U“ë•ø™0g¿OIÔõLŒ°•£Ûª¦ÁE~^\O×S{E^{%ì\Z:OèO¬êö`f¦FÆ#í,K³Ö‚%DQÆNÃµdÖ(ºdpqÒŞìxn³ÈÖŒ4q¡äv€…1†í¹‡iÉeG~WÄ[EFRìW««nEl’øıjÀ¸TÚÅ»·vËøÖ€••`ìı4ŠÈ—ØUj.ovÕr`İî,¨ZÍ<&úJWƒ½ÆË­PQrkÕÕ
·jJ-Ñ"æ«¨å^a(4Ù¨
‘IJ¡¾Ìt7ùá°.\sÈ·¡U‚÷ÒKõÕÇYW»U¡ºœòûÏX·2ÂªÆ×MüÚİ»™×±ş~s§€^é¾it»`ëıà<Şau<G}Jm¦Ñ<Mz¯°½äŞv“ò~T»W´ã´®Èö²†¿‡ö—ææYĞ¼Ş÷öS¯ôzÚFµ—õKÑàu5E1k2½~­Ï£',0o#?<…”·,%Êÿ¸¦šx(7I]#ÿe&I¹D]ÿğ:8¢¢8N÷;û.…‘¡¹GÜûjS¹HCWp¬ä„>{t*œÈ%¹&õµ•`ØO)*	Î½ °—‹ùÑ$Fø½‰ë€&F¦?¼“ÆŒV~œ®*`‘x8‡OW«ëàg™CñëJ½èê©hÂî$ùĞÕb
sèuâ§Æ[XGÖ§ÜÖ\Mä·Sà‹\M¦óÔöåØrF¥ó„üeºArÍÙŞ¸JbŒ•ûJı-¬&füIÅhXOT÷CĞS‹ÛŞy(Pœ×À¬öçv¨_Ë7—¤Z Ç©}Ú¹å‹b[a¬çÅ¹"“¯&t‘İ\s[şÍ	csõ&C.Ì;L]s“è†®(Æà¡^£ÚëG	U›	{€xÕ9Ç1Êõtúlf€$p8ÏO…~M1Ñ“0?’¦ĞAØšı¯M†ùæ ‰é±vQúKJÒÃø9~# ÿ=h~ø?hïÓ—/İoÌ%±ÚCh.™9‘GäL)—ÂËÂökSÔÍÅa.RQ­†ùS.ÍC•°/ç0§£×|{+LMÇ[îM±©wsF‡ÅUo9#õ÷MD­~WWË 7WÅ½;àÑRq¶° MÔ&ê˜îXj6E?§ıè§—âu¹,¹2 Ÿ¦„V&ùÓŸ)À¥s&èIù‘Û8’Ttp?o	W>r Â}£¶õ[¹Wî÷`F‘PBCz~G øIÈ6˜êş_ Ä 	»P´Ç>4cS*CĞàğî'Ğ] %e]ˆÿò d™ü‹»Àà˜¼fªaîr6Ş1ÒĞxîî Zå®Ú%tÕÀ»0Rx“~
ìP‡İQx?¸ÍsáÏJóÕ–QcÛ‚™Ş\J¾AûUéğQÂÕT®a ±kÕÄÔğ‡ÂÒÄàŞ›šÑ]aTDĞZ4y;ÎØÉE£,Ê|c’™ÛCe;#ÜâSnÓ†‡ÒåŒ#èÆ5ìFMü•útc}[7Á¿ä¤cœ‡aÎ*=j¬‰ -—Kä%ÜÖÊÊüŸl·qAåÈ/†-"’¹ûÃŞC'Mö4äƒK&’Geè<_Eµ?µ=êÔ"‡Fí³œèóbe…!Ş½é	Q‰úÁxÛÈú‘¯±î3îô¼%¹1Òs’*– †ıÆ¾JÃƒ¨ƒøsdNI&Ñ}AwZ†Õ7yådbÎœÒ%¨?çªGY¹yğhÚ8‡Q·l;×Û¿9Ùì†j„ÛY®õSŞVQ²lU¡³ñ7Kj<ß2Dñ¹§U50fÆuqv{ğï…aÈ’›‰‚LÁ/LYğß¤Ëjªï”ö <á>ú»è¹ø±ªœ¯iî´±
GY&×øgVßz«Påü.XóİŠß\µÄBE¿F×5a¬”·j¢İ˜ëü‰òVÉw9œÙÒÜë¹fbšƒÑ‚JÈÕ,4tó'ÅÑ1z- 2vîb]°1œºX‘MŸìÓƒ@Â[]ÎábÇ¤GšÅB&ü!RÁ