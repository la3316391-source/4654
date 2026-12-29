# subdomain-takeover

# Subdomain Takeover â€” Detection & Exploitation Playbook


## 1. CORE CONCEPT

Subdomain takeover occurs when:

1. `sub.target.com` has a DNS record (CNAME, NS, A) pointing to an external service
2. The external resource is **no longer provisioned** (deleted S3 bucket, removed Heroku app, etc.)
3. The attacker can **register/claim** that exact resource name on the provider
4. The attacker now controls content served under `sub.target.com`

**Impact**: cookie theft (parent domain cookies), OAuth token interception, phishing under trusted domain, CSP bypass via whitelisted subdomain.  
ï¼ˆå†å²æ–‡æ¡ˆé‡Œçš„ CORS bypassï¼šä»…ä½œå±å®³é“¾ç†è§£ï¼›**SRC ä¸å•ç‹¬æŒ–/å†™ CORS**ã€‚ï¼‰

---

## 2. DETECTION METHODOLOGY

### 2.1 CNAME Enumeration

```
1. Collect subdomains (amass, subfinder, assetfinder, crt.sh, SecurityTrails)
2. Resolve DNS for each:
   dig CNAME sub.target.com +short
3. For each CNAME â†’ check if the CNAME target returns NXDOMAIN or a provider error
4. Match error response against fingerprint table (Section 3)
```

### 2.2 Key Signals

| Signal | Meaning |
|---|---|
| CNAME â†’ `xxx.s3.amazonaws.com` + HTTP 404 "NoSuchBucket" | S3 bucket deleted, claimable |
| CNAME â†’ `xxx.herokuapp.com` + "No such app" | Heroku app deleted |
| CNAME â†’ `xxx.github.io` + 404 "There isn't a GitHub Pages site here" | GitHub Pages unclaimed |
| NXDOMAIN on the CNAME target domain itself | Target domain expired or never existed |
| CNAME â†’ provider but HTTP 200 with default parking page | May or may not be claimable â€” verify |

### 2.3 Automated Tools

| Tool | Purpose |
|---|---|
| `subjack` | Automated CNAME takeover checking |
| `nuclei -t takeovers/` | Nuclei takeover detection templates |
| `can-i-take-over-xyz` (GitHub) | Reference for which services are vulnerable |
| `dnsreaper` | Multi-provider takeover scanner |
| `subzy` | Fast subdomain takeover verification |

---

## 3. SERVICE PROVIDER FINGERPRINT TABLE

| Provider | CNAME Pattern | Fingerprint (HTTP Response) | Claimable? |
|---|---|---|---|
| **AWS S3** | `*.s3.amazonaws.com` / `*.s3-website-*.amazonaws.com` | `NoSuchBucket` (404) | Yes â€” create bucket with matching name |
| **GitHub Pages** | `*.github.io` | `There isn't a GitHub Pages site here` (404) | Yes â€” create repo + enable Pages |
| **Heroku** | `*.herokuapp.com` / `*.herokudns.com` | `No such app` | Yes â€” create app with matching name |
| **Azure** | `*.azurewebsites.net` / `*.cloudapp.azure.com` / `*.trafficmanager.net` | Various default pages, NXDOMAIN | Yes â€” register matching resource |
| **Shopify** | `*.myshopify.com` | `Sorry, this shop is currently unavailable` | Yes â€” create shop, add custom domain |
| **Fastly** | CNAME to Fastly edge | `Fastly error: unknown domain` | Yes â€” add domain to Fastly service |
| **Pantheon** | `*.pantheonsite.io` | `404 Site Not Found` with Pantheon branding | Yes |
| **Tumblr** | `*.tumblr.com` (custom domain CNAME) | `There's nothing here` / `Whatever you were looking for doesn't exist` | Yes |
| **WordPress.com** | CNAME to `*.wordpress.com` | `Do you want to register` | Yes â€” claim domain in WP.com |
| **Zendesk** | `*.zendesk.com` | `Help Center Closed` / Zendesk branding on error | Yes â€” create matching subdomain |
| **Unbounce** | `*.unbouncepages.com` | `The requested URL was not found` | Yes |
| **Ghost** | `*.ghost.io` | `404 Not Found` Ghost error | Yes |
| **Surge.sh** | `*.surge.sh` | `project not found` | Yes |
| **Fly.io** | CNAME to `*.fly.dev` | Fly.io default 404 | Yes |

---

## 4. TAKEOVER PROCEDURE â€” COMMON PROVIDERS

### 4.1 AWS S3

```
1. Confirm: curl -s http://sub.target.com â†’ "NoSuchBucket"
2. Extract bucket name from CNAME (e.g., sub.target.com.s3.amazonaws.com â†’ bucket = "sub.target.com")
3. aws s3 mb s3://sub.target.com --region <region>
4. Upload index.html proving control
5. Enable static website hosting
```

### 4.2 GitHub Pages

```
1. Confirm: curl -s https://sub.target.com â†’ "There isn't a GitHub Pages site here"
2. Create GitHub repo (any name)
3. Add CNAME file containing "sub.target.com"
4. Enable GitHub Pages in repo settings
5. Wait for DNS propagation (GitHub verifies CNAME match)
```

### 4.3 Heroku

```
1. Confirm: curl -s http://sub.target.com â†’ "No such app"
2. heroku create <app-name-from-cname>
3. heroku domains:add sub.target.com
4. Deploy proof-of-concept page
```

---

## 5. NS TAKEOVER â€” HIGH SEVERITY

NS takeover is **far more dangerous** than CNAME takeover: you control **all DNS resolution** for the zone.

### How It Happens

```
target.com NS â†’ ns1.expireddomain.com
                 â†“
attacker registers expireddomain.com
                 â†“
attacker now controls ALL DNS for target.com
(A records, MX records, TXT records â€” everything)
```

### Detection

```
1. Enumerate NS records: dig NS target.com +short
2. Check each NS domain: whois ns1.example.com â†’ is the domain expired or available?
3. Also check: dig A ns1.example.com â†’ NXDOMAIN/SERVFAIL?
4. Subdelegated zones: check NS for sub.target.com specifically
```

### Impact

- Full domain takeover (serve any content, intercept email, issue TLS certs via DNS-01)
- Issue DV certificates from any CA using DNS challenge
- Modify SPF/DKIM/DMARC â†’ send authenticated email as target

---

## 6. MX TAKEOVER â€” EMAIL INTERCEPTION

When MX records point to deprovisioned mail services:

```
target.com MX â†’ mail.deadservice.com (service discontinued)
```

If attacker can claim `mail.deadservice.com` or the mail tenant:
- Receive password reset emails
- Intercept sensitive communications
- Potentially reset accounts that use email-based auth

### Common Scenario

Expired Google Workspace / Microsoft 365 tenant â†’ MX still points to Google/Microsoft â†’ attacker creates new tenant and claims the domain.

---

## 7. WILDCARD DNS RISKS

If `*.target.com` has a wildcard CNAME to a claimable service:
- **Every** undefined subdomain is vulnerable
- `anything.target.com` can be taken over
- Massively increases attack surface

Detection: `dig A random1234567.target.com` â€” if it resolves, wildcard exists.

---

## 8. DETECTION & EXPLOITATION DECISION TREE

```
Subdomain discovered (sub.target.com)?
â”œâ”€â”€ Resolve DNS records
â”‚   â”œâ”€â”€ Has CNAME â†’ external service?
â”‚   â”‚   â”œâ”€â”€ HTTP response matches known fingerprint? (Section 3)
â”‚   â”‚   â”‚   â”œâ”€â”€ YES â†’ Attempt claim on provider (Section 4)
â”‚   â”‚   â”‚   â”‚   â”œâ”€â”€ Claim successful â†’ TAKEOVER CONFIRMED
â”‚   â”‚   â”‚   â”‚   â””â”€â”€ Claim blocked (name reserved, region locked) â†’ document, try variations
â”‚   â”‚   â”‚   â””â”€â”€ NO â†’ Service active, no takeover
â”‚   â”‚   â””â”€â”€ CNAME target NXDOMAIN?
â”‚   â”‚       â”œâ”€â”€ Target is a registrable domain? â†’ Register it â†’ full control
â”‚   â”‚       â””â”€â”€ Target is a subdomain of active provider â†’ check provider claim process
â”‚   â”‚
â”‚   â”œâ”€â”€ Has NS records â†’ external nameserver?
â”‚   â”‚   â”œâ”€â”€ NS domain expired/available? â†’ Register â†’ FULL ZONE TAKEOVER
â”‚   â”‚   â””â”€â”€ NS domain active â†’ no takeover
â”‚   â”‚
â”‚   â”œâ”€â”€ Has MX â†’ external mail service?
â”‚   â”‚   â”œâ”€â”€ Mail service deprovisioned/claimable? â†’ Claim tenant â†’ EMAIL INTERCEPTION
â”‚   â”‚   â””â”€â”€ Active mail service â†’ no takeover
â”‚   â”‚
â”‚   â””â”€â”€ Has A record â†’ IP address?
â”‚       â”œâ”€â”€ IP belongs to elastic cloud (AWS EIP, Azure, GCP)?
â”‚       â”‚   â”œâ”€â”€ IP unassigned? â†’ Claim IP â†’ serve content
â”‚       â”‚   â””â”€â”€ IP assigned to another customer â†’ no takeover
â”‚       â””â”€â”€ IP belongs to dedicated server â†’ no takeover
â”‚
â””â”€â”€ Post-takeover impact assessment
    â”œâ”€â”€ Shared cookies with parent domain? â†’ Session hijacking
    â”œâ”€â”€ ï¼ˆå‹¿å•ç‹¬æŠ¥ CORSï¼‰å­åŸŸ XSS / æ¥ç®¡åçš„æ•æ„Ÿè¯»/å†™ â†’ å†™ä¸»ä¸šåŠ¡æ´
    â”œâ”€â”€ CSP whitelists *.target.com? â†’ XSS via taken-over subdomaÛ–KŞÑ;«ˆfÃQò‚1¦Ù[^şnøÂW–D¤Œ¡æºx+P¯åJš’«Ê'¥ÚSïîÛ8›~`¸¹£ı@ë5©(ibºö†azqéEª…"	Q´‰UŠeœûÏ=&Q ÿy–~£Ml˜N•pÄ…Gıtœ¶›Z™î¿ÒÌ£ğX2t‡¨Hèğá46=Ó¿wë¶Š‡ËÕ(áí¦XŒ4õ\à-y¦çøâ×o?´&Šğµ£1BŸ«<ÖN YYş^ÁUé±“jGÁ;‡F‹FHèyÂ(TbılcH ì>?’,È }–-Í&×I°ÈÏî$Õ]înäzõ<Ó_YeÚ)×ÓÌj<ÚN$´æ*Z6ÑEJ¾Ğğ Ä¬Ø¦$YlRèmíF:cy«$¬êìÎ¯î¤¬'¿ŸacÇ²GqÃı6Œú4Á‹­×t Kc½Xqİ‰µ¶´ùÊï!@•	× ˜¬ô Ùv³'‡8œ4§G6ƒcXR¹œ\|sg[zA•18-+WtÉ?7€/ª¦sWƒQò³¶ùcø=ôæP}4Û·h¨ú¾ÔÚŞµ–)Û¸×_ùí«7•f•°)=‘¼Œø·}¿Ü¡	› è¸kî!åÜ&1d†LJP÷(ÃùMç,±ëÓx¼>VÙÄÅ•CÙhÒ¥pQuŞ@mm„âÖ¬‰¨ËìÁZú°2zCnIV±pÒšzS…‹€ğGÿW;~Qé@}Xg
Ñ\õ“Æ´¿dt_$CˆCF‰­ Š?@¼wˆuİëª—DÍ&séidt‰¤Óá²ˆ
LUÛœ©ŞáIÔT±€à‰ÓúáÈÊ–6²¿33>O_‡ç”‹{º,´æC8UÙä‘‡©\‰NMo6r”	<ÄVw/ó™|ŠË#Õ‘à¯Ã÷t,ü·‰Q¤[UıÂök¨ÎÔ/.N§QÌX=C¡Ë\ë.;2‰-pilOsûã¼rßª&/%™Ã;|™Ï”¨i|İÉïÆœ†‹BõîWP7¿¯Î­¶Ã+9}$"\)'ÕÍ,µ8ğûvÊˆ>„ÚÄ•:‹í;™éÕGY6{c\qôÖœh.ì€-ëlë Cqçó'™9:=,ìâ²a¹ÕlÄÏH´wQLfÈ —rÒÎc5a“^å¦Ó¤@ˆşÉ,ei(ƒî@§6Ÿ—±‡kLVÃWö"Ñq!ÆB´NÅ~¿HØÍ7Q*¢´ØÛäu»µê™…"i•BÑÌ¯ÇP%Eq)Jp4'Àâtvs*#ÁËU§°dÕé
î2y¾Ù~%+Ojˆ‹ÒÜO—Û”oxOmå¯ì¦Àç×²++ıÎaKÔÚ6pÓ"ÉÓ"aæk­Jqè6±€ÅO©t2:ÊšÊ/²åeÔ»qä‰ñçô\-~'•€Uc4\5D$–sJ)Â ³¦qA°Fèƒè÷U¬6(jú\&’k~ Ä\òÔeÙ©ˆRj•ìö'CW›©¼½>z=p{–´³¢§zj¨ÃV¡ ¤X©„Å!¶‡ùZ —.#Šã·v´/½N@_½u=yİëã…øÒ„:y­óá­$T¬7¢¼:ÇmÃUGl±C_ıyÑ1;Öv1çqRb ÅÛ¿b¥&û7	d—d£İÚ4Ş%×Œ.+ØL^gd†;˜ú„(F®½–[œOOíAlB§ó¶¦‰ét¯–Ë6İXÜŒ>N£ÿ.J¨J^¥D˜¬ßv¥æÀ…3ğD~bYà}ªûêÅB6!¾ÿ|®gŸ»MXÓ&E¤ğqÎ,3CòHõ'TPÚÊ(}Ás£gâJ«ZVèÒ;š3ÿL€-”O©ûsÉğQíÿ3™ÊİyT¿W±òÊWÀ#öQÖ7â(Úõ~Ú‹{0h_N¬okäSœ0ÓEŸf__D7/'ÁuŸ»a “2^b’¤$™A†R5¦A·ÎögËBÑÒrËèÈØ²T^`
e½Ôˆ)òüØ¡Ì6{ÁËo÷—ÈHˆÂØ‰¡{±‹qIztàïQi»°¤raFÔ¯İ™*A%—÷ç@Ç”Ì®œñ^ğ#„œMİfgÈ pPhP