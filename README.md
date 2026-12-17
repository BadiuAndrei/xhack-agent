# sawxhack-agent — kit agent de securitate ofensivă (adaptat după XHack AI 4.0.1)

Kit propriu pentru un agent de testare de securitate, recuperat **exclusiv prin analiză statică** din arhiva oficială XHack AI 4.0.1 și din pachetul `sdada`, plus un toolkit local stdlib-only și definiții de agent OpenCode.
Scop: testare de securitate **doar pe sisteme proprii sau pentru care ai autorizare scrisă** (pentest, bug bounty în scope, CTF/lab).

> Binarele analizate (`xhack.exe`, `XHackFree.exe`) **nu au fost rulate**. Nu există sursă Python completă recuperată: `xhack.exe` este compilat cu Nuitka, iar din el au fost extrase static prompturi, constante text, nume de module/clase și descrieri de unelte.
>
> **Status instalare:** agenții **NU sunt instalați** în `C:\Users\user\.config\opencode\agents\` — kitul stă doar aici, în `D:\AI\xhack-agent\`. Instalarea e opțională și e descrisă mai jos.

---

## 1. Structura completă (unde e fiecare lucru)

```text
D:\AI\xhack-agent\
├─ README.md                              acest fișier
│
├─ opencode\agents\                       definiții de agent OpenCode V2 (gata de copiat, NEinstalate)
│  ├─ xhack-adapted.md                    agent PRINCIPAL: corp = prompts\adapted-agent-system.md + frontmatter permisiuni
│  ├─ xhack-recon.md                      subagent recon (subdomain/port/tech/OSINT/endpoint discovery)
│  ├─ xhack-scanner.md                    subagent vulnerability scanner (web, fuzzing, injection, OWASP Top 10)
│  ├─ xhack-exploit.md                    subagent verificare exploit / PoC / impact / CVSS
│  └─ xhack-full-hunt.md                  subagent pipeline complet (recon → scan → verify → report)
│
├─ prompts\                               materiale de prompt (originale XHack + derivate + adaptate)
│  ├─ adapted-agent-system.md             promptul de sistem adaptat (sursa pentru opencode\agents\xhack-adapted.md)
│  ├─ cli.md                              [XHACK OFICIAL] promptul principal din arhivă
│  ├─ compact.md                          [XHACK OFICIAL] prompt compactare context
│  ├─ project_context.md                  [XHACK OFICIAL] prompt context proiect
│  ├─ dangerous_directory.md              [XHACK OFICIAL] prompt director periculos
│  ├─ tests.md                            [XHACK OFICIAL] fragment teste
│  ├─ subagents\                          [DERIVAT din xhack.exe] prompturi subagenți + operating brief
│  │  ├─ recon.md                         recon
│  │  ├─ vulnerability-scanner.md         scanner (HIGH priority)
│  │  ├─ exploit-verification.md          exploit
│  │  ├─ full-hunt-orchestrator.md        full_hunt
│  │  ├─ explore.md                       explore (read-only) + brief-ul de explorer
│  │  ├─ custom.md                        template custom (launch_agent custom_prompt)
│  │  └─ subagent-operating-brief.md      brief comun subagenți + mesaje reluare/compactare
│  ├─ autonomous\                         [DERIVAT din xhack.exe] mod autonom
│  │  ├─ autonomous-driver.md             start / keep going / wrap up / resume / ask policy / supervisor
│  │  ├─ cohunter.md                      prompt CoHunter persistent + descriere unealtă
│  │  └─ full-hunt-brief.md               brief bug-bounty complet + fragment hunt_map
│  ├─ examples\
│  │  └─ attack-surface-audit-prompt.md   [DERIVAT din xhack.exe] exemplu prompt audit suprafață de atac
│  ├─ fragments\                          [DERIVAT din xhack.exe] fragmente de system prompt
│  │  ├─ tool-usage-instructions.md       blocul TOOL USAGE INSTRUCTIONS (parametri exacți, priority rules)
│  │  ├─ environment-windows-wsl.md       Windows/WSL, comenzi, workdirPolicy, git commit signature
│  │  ├─ plan-mode.md                     Plan mode (read-only, submit_plan)
│  │  ├─ workflow-mode.md                 Workflow mode (graf de pași, advance/approve)
│  │  └─ project-context-blocks.md        memorie, project instructions, task-uri, skills, PDF, compactare, /init
│  └─ tools\
│     ├─ bash.md, grep.md, read_file.md, search_replace.md, todo.md, write_file.md   [XHACK OFICIAL]
│     ├─ tool-catalog.md                  [DERIVAT] catalogul celor 35 unelte + permisiuni + acțiuni + mapare
│     └─ raw-tool-descriptions.txt        [DERIVAT] descrieri brute din xhack.exe (~100 KB, cu offset-uri)
│
├─ tools\
│  └─ xhack_tools.py                      [PROPRIU] toolkit local stdlib-only (hunt_map, repeater, log_vuln, js_hunt)
│
└─ reference\                             material de referință (NU se distribuie)
   ├─ sdada\                              [TERȚ] pachetul sdada din Downloads (bridge/launcher/config exemplu; FĂRĂ .env)
   │  ├─ profilo-config.toml              config XHack: provideri, permisiuni unelte, allowlist/denylist, limite
   │  ├─ LEGGIMI.txt                      descrierea pachetului (italiană)
   │  ├─ xhack_bridge.py                  bridge-ul local al pachetului
   │  ├─ xhack_launcher.py                launcher
   │  └─ installa.ps1                     script instalare pachet
   └─ xhack-4.0.1\
      └─ xhack_exe_textruns.txt           [DERIVAT] dump de șiruri text din xhack.exe (~3 MB, cu offset-uri)
```

Total: 43 de fișiere. Sursele originale (arhiva `xhack.zip` 389 MB, `xhack.exe` 239 MB, dump-urile ASCII) au rămas în `C:\Users\user\AppData\Local\Temp\opencode\xhack-dl\` — kitul nu depinde de ele și pot fi șterse oricând.

---

## 2. Proveniență — ce e din XHack și ce nu

### A. Fișiere XHack oficiale, copiate byte-cu-byte din `xhack.zip` (11)
Verificate cu SHA-256 identic față de `xhack/xhack/core/prompts/` și `.../core/tools/builtins/prompts/`:

| Fișier în kit | Sursă în arhivă |
|---|---|
| `prompts\cli.md` | `xhack\core\prompts\cli.md` |
| `prompts\compact.md` | `xhack\core\prompts\compact.md` |
| `prompts\dangerous_directory.md` | `xhack\core\prompts\dangerous_directory.md` |
| `prompts\project_context.md` | `xhack\core\prompts\project_context.md` |
| `prompts\tests.md` | `xhack\core\prompts\tests.md` |
| `prompts\tools\bash.md` | `xhack\core\tools\builtins\prompts\bash.md` |
| `prompts\tools\grep.md` | `...\prompts\grep.md` |
| `prompts\tools\read_file.md` | `...\prompts\read_file.md` |
| `prompts\tools\search_replace.md` | `...\prompts\search_replace.md` |
| `prompts\tools\todo.md` | `...\prompts\todo.md` |
| `prompts\tools\write_file.md` | `...\prompts\write_file.md` |

### B. Fișiere create de noi, dar cu conținut extras/derivat din XHack (nu există ca atare în arhivă)
- `prompts\subagents\*.md` (7) — prompturi extrase din constantele text ale `xhack.exe`
- `prompts\autonomous\*.md` (3) — prompturi autonome/CoHunter extrase din `xhack.exe`
- `prompts\fragments\*.md` (5) — fragmente de system prompt extrase din `xhack.exe`
- `prompts\examples\attack-surface-audit-prompt.md` — exemplu extras din `xhack.exe`
- `prompts\tools\tool-catalog.md` + `prompts\tools\raw-tool-descriptions.txt` — descrieri din `xhack.exe` + config `sdada`
- `reference\xhack-4.0.1\xhack_exe_textruns.txt` — dump de șiruri din `xhack.exe`

### C. Proprii / terț — nu sunt din XHack
- `tools\xhack_tools.py` — scris de noi, stdlib-only
- `opencode\agents\*.md` — scrise de noi; `xhack-adapted.md` și subagenții conțin adaptări ale prompturilor XHack (~25% din promptul principal e formulare rămasă apropiată de `cli.md`)
- `prompts\adapted-agent-system.md` — adaptarea noastră a lui `cli.md` pentru unelte generice
- `README.md` — acest fișier
- `reference\sdada\*` — pachet terț din `C:\Users\user\Downloads\animatiicufar\sdada` (fără `profilo\.env`, care conținea chei și **nu** a fost copiat)

### Distribuire către alții
- **NU se dau mai departe:** tot ce e categoria A, B, dump-ul din `reference\xhack-4.0.1\`, `reference\sdada\` (cod terț + posibilă încălcare ToS XHack prin bridge), precum și agenții/promptul adaptat în forma actuală (conțin text derivat/verbatim).
- **SE POT da liber:** `tools\xhack_tools.py`, README-ul propriu, mapările de unelte, ideile de flux.
- Pentru distribuire publică: de făcut un pachet „curat” (`xhack-agent-share\`) cu `xhack_tools.py` + agenții rescriși de la zero ca text original, fără numele „XHack” (marcă înregistrată) și cu licență MIT + disclaimer „doar pe ținte autorizate”.
- Nu include niciodată chei/tokenuri (`.env`) sau binarele `xhack.exe` / `XHackFree.exe`.

---

## 3. Cum se folosește în OpenCode (de făcut manual când vrei)

1. Copiază definițiile de agent în config-ul global (sau în `.opencode\agents\` al unui proiect):

   ```powershell
   # global — disponibil în orice proiect
   Copy-Item 'D:\AI\xhack-agent\opencode\agents\*.md' "$env:USERPROFILE\.config\opencode\agents\"

   # doar pentru un proiect anume
   New-Item -ItemType Directory -Force -Path '<proiect>\.opencode\agents' | Out-Null
   Copy-Item 'D:\AI\xhack-agent\opencode\agents\*.md' '<proiect>\.opencode\agents\'
   ```

2. În OpenCode alege agentul **`xhack-adapted`** (primary). Subagenții `xhack-recon`, `xhack-scanner`, `xhack-exploit`, `xhack-full-hunt` apar în catalogul de subagenți (alături de `explore` built-in).
3. Permisiuni implicite în `xhack-adapted.md`: `shell` = `ask`, `edit` = `ask`, `webfetch`/`websearch`/`subagent` = `allow` (similar profilului `sdada`: `bash`/`powershell`/`write_file` = ask). Le poți schimba în lista `permissions` din frontmatter.
4. **Toolkit-ul:** promptul cheamă `python tools\xhack_tools.py ...` (cale relativă) → copiază folderul `tools\` în proiectul în care lucrează agentul, **sau** spune-i în brief să folosească calea absolută `python D:\AI\xhack-agent\tools\xhack_tools.py ...`, **sau** adaugă `D:\AI\xhack-agent\tools` în PATH.
5. **`prompts\`** nu se încarcă automat — e material de referință/playbook. Ca să-l aibă mereu, adaugă fișierele dorite la `instructions` în `opencode.json`, sau cere-i agentului să citească din `D:\AI\xhack-agent\prompts\...`.
6. În primul mesaj dă-i explicit: **scope-ul autorizat** (domenii/IP-uri), regulile (rate limit, teste interzise), credențialele de test și bugetul de timp.

### Pentru alt AI (Claude Code, Codex CLI, Cursor etc.)
- Dă-i ca system prompt / custom instructions corpul lui `opencode\agents\xhack-adapted.md` (fără frontmatter) sau `prompts\adapted-agent-system.md`.
- Are nevoie de acces la shell/browser și la `xhack_tools.py` (Python 3.10+, doar stdlib).
- „Folderul” ca atare contează doar dacă unealta citește din el (`AGENTS.md`, `.opencode\agents\` etc.).

---

## 4. Mapare unelte XHack → kit

| Unealtă XHack | Înlocuitor în kit |
|---|---|
| `hunt_map` | `python tools\xhack_tools.py hunt_map ...` |
| `repeater` | `python tools\xhack_tools.py repeater ...` |
| `log_vulnerability` | `python tools\xhack_tools.py log_vuln ...` |
| `js_hunter` | `python tools\xhack_tools.py js_hunt ...` + read/grep pe bundle-uri |
| `bug_hunt` (browser) | uneltele browser ale agentului gazdă + `repeater`/`js_hunt` |
| `bash` / `powershell` / `shell` | unealta shell (PowerShell nativ; `wsl -e bash -c "..."` pentru unelte Linux) |
| `launch_agent` (recon/scanner/exploit/full_hunt/explore) | subagenții `xhack-*` + `explore` built-in |
| `todo`, `memory`, `workflow`, `skill` | lista todo a agentului, notițe în workspace, plan numerotat, `skill` |
| `ask_operator` | unealta `question` (doar când ești blocat: credențiale, scope, acțiune riscantă) |
| `url_scraper` / `internet_search` | `webfetch` / `websearch` |
| `collaborator` (OOB) | `interactsh-client` sau alt serviciu de callback DNS/HTTP, dacă e instalat |
| `cloud`, `soc`, `mcp`, mobile (`adb_control`, `frida_run`, `apk_analyze`, `ipa_analyze`, `mobile_setup`) | CLI-uri externe (`aws`, `prowler`, `frida`, `adb`, `jadx`, `androguard`, servere MCP) prin shell |

---

## 5. Referință toolkit `tools\xhack_tools.py`

Python 3.10+, doar biblioteca standard, stare în `./.xhack/` (sau `--dir`). Testat local cu server HTTP de probă.

### `hunt_map` — harta programului (scope, endpointuri, teste, coverage)

```powershell
python tools\xhack_tools.py hunt_map init --program "Acme BB" --scope acme.test api.acme.test --out-of-scope blog.acme.test --rules "max 5 rps; no DELETE"
python tools\xhack_tools.py hunt_map add-endpoint --url https://api.acme.test/v1/users --method GET --params id,role --source js
python tools\xhack_tools.py hunt_map mark --url https://api.acme.test/v1/users --method GET --vclass IDOR --result tested_clean --note "anon=401, userB=403"
python tools\xhack_tools.py hunt_map brief        # scope, rules, endpointuri netestate, teste recente
python tools\xhack_tools.py hunt_map list
```

`--result`: `tested_clean | confirmed | suspected | skipped`. Stare: `.xhack\hunt_map.json`.

### `repeater` — replay request HTTP brut, payload vs control, matrice auth

Fișierul de request: prima linie `METHOD /path HTTP/1.1`, apoi headere, linie goală, body (exact ca în Burp).

```powershell
# replay simplu
python tools\xhack_tools.py repeater replay --request req.http --base-url https://target.test --set-header "Authorization: Bearer ..."

# payload vs control (payload-ul trebuie să conțină efectul, controlul NU)
python tools\xhack_tools.py repeater compare --payload payload.http --control control.http --base-url https://target.test --expect "SQL syntax" --show-diff

# matrix access-control: replay ca fiecare profil + anonim, semnalează body-uri identice
python tools\xhack_tools.py repeater matrix --request req.http --profiles profiles.json --base-url https://target.test
```

Opțiuni: `--replace old=new` (în body și URL-encodat în path), `--remove-header Name`, `--body`, `--method`, `--expect-time-min` (blind/timing), `--json`, `--save`, `--insecure`, `--timeout`.
`profiles.json` = `{"user_a": {"Cookie": "..."}, "user_b": {"Authorization": "Bearer ..."}}`.
Capturile salvate: `.xhack\captures.json`.

### `log_vuln` — findings + verificare HTTP automată + raport Markdown

```powershell
python tools\xhack_tools.py log_vuln add --title "SQL Injection in /login (username)" --severity high --cvss 8.1 ^
  --cwe CWE-89 --target https://target.test --location "/login" --param username ^
  --description "..." --impact "..." --proof "..." --repro "..." --remediation "..." ^
  --payload payload.http --control control.http --base-url https://target.test --expect "SQL syntax"

python tools\xhack_tools.py log_vuln list
python tools\xhack_tools.py log_vuln verify --id VULN-XXXXXX --payload payload.http --control control.http --base-url https://target.test --expect "SQL syntax"
python tools\xhack_tools.py log_vuln report --out final_report.md
```

- Cu `--payload` + `--control`: finding-ul e `verified` doar când regex-ul `--expect` apare în payload și NU în control (fără `--expect`: când status/body diferă).
- Fără verificare rămâne `SUSPECTED (neverificat)`.
- CVSS trebuie să corespundă benzii: critical 9.0–10, high 7–8.9, medium 4–6.9, low 0.1–3.9, info 0.
- Stare: `.xhack\findings.json`; raport per finding: `.xhack\reports\<ID>.md`; raport final: `final_report.md`.

### `js_hunt` — descărcare JS + scanare secrete + extragere endpointuri

```powershell
python tools\xhack_tools.py js_hunt --url https://target.test/app.js --url https://target.test/main.js --endpoints --out js-findings.json
python tools\xhack_tools.py js_hunt --file saved_bundle.js --endpoints
```

Detectează: AWS keys, Google API keys, Stripe live, GitHub/Slack tokens, JWT, chei private, `api_key`/`token`/`password` generice, Firebase/S3 URLs, endpointuri relative și absolute (stil LinkFinder).

---

## 6. Verificări făcute (dovadă)

- `py_compile` pe `xhack_tools.py`: OK; `--help` pe toate subcomenzile: OK.
- Test funcțional cu server HTTP local: `hunt_map` init/add-endpoint/brief/mark OK; `repeater replay` OK; `repeater compare` cu `--expect "sql syntax"` → `VERIFIED`; `log_vuln add` cu payload+control → `verified: true`, raport generat; `log_vuln report` → `final_report.md`; `js_hunt` pe bundle de probă → 3 secrete (AWS key, Google API key, JWT) + 2 endpointuri.
- Frontmatter YAML valid la toate cele 5 fișiere din `opencode\agents\` (verificare basică: `description`, `mode`, `permissions`; fără `: ` în description).
- Hash SHA-256: cele 11 fișiere din categoria A identice cu extracția din `xhack.zip`.

---

## 7. Ce nu s-a recuperat / limitări

- Sursa Python completă a aplicației: `xhack.exe` e Nuitka (fără cookie PyInstaller); s-au obținut doar șiruri și constante.
- Cele 46 de „skill-uri” din dashboard-ul web `app.xhack.io` — rămân în contul XHack, nu sunt fișiere descărcabile; `skill_paths = []`.
- `bug_hunt` (browser integrat), `collaborator` (OOB), `cloud`, `soc`, `mcp`, uneltele mobile nu au echivalent complet în kit — doar mapare către unelte externe/CLI-uri.
- `xhack_tools.py` nu are: OOB callback, workflow runner, suport PDF, captcha, browser automation.

---

## 8. Idei pentru viitor (TODO)

- [ ] Pachet „curat” de distribuit: `xhack-agent-share\` + zip, cu prompturi rescrise original/rebranduite și licență MIT + disclaimer.
- [ ] Instalare opțională a agenților în `~/.config/opencode/agents\` (comanda din secțiunea 3).
- [ ] Adăugat `tools\` în PATH sau copiat în proiectele în care se folosește agentul.
- [ ] Extindere `xhack_tools.py`: subcomandă `oob` (interactsh dacă există), `workflow` minimal, import capturi direct din fișier HAR, export CSV al findings.
- [ ] Eventual `instructions` în `opencode.json` pentru încărcarea automată a playbook-urilor din `prompts\`.
- [ ] Dacă se dorește: reparat/curățat `reference\sdada\` (nu se distribuie; conține bridge terț).

---

## 9. Note de siguranță

- Folosește agentul doar pe ținte proprii sau autorizate; scrie scope-ul și regulile în `hunt_map` și în brief-ul fiecărui subagent.
- Fără DoS/DDoS, fără acțiuni distructive, fără exfiltrare de date mai mult decât PoC-ul minim; cere confirmarea utilizatorului pentru acțiuni ireversibile.
- Subagenții `xhack-*` nu pot lansa alți subagenți (`subagent: deny`) și nu au voie să iasă din scope.
- Nu copia `.env` sau chei API în kit/rapoarte; pachetul `sdada` conținea chei în `profilo\.env`, care **nu** a fost copiat.
- Nu prezenta kitul ca produs oficial XHack și nu redistribui fișierele din categoria A/B.
