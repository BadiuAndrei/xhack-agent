# Catalogul uneltelor XHack (35 în config-ul `sdada` + aliasuri)

Extras din `xhack.exe` (clasele `xhack/core/tools/builtins/*`), din `profilo/config.toml` (permission, allowlist/denylist, limite) și din prompturile `core/tools/builtins/prompts/*.md`.
Descrierile brute complete (inclusiv mesaje de eroare, parametri, snippeturi JS) sunt în `raw-tool-descriptions.txt`.

| # | Unealtă | Permisiune `sdada` | Ce face (descriere extrasă / acțiuni) |
|---|----------|--------------------|----------------------------------------|
| 1 | `ask_operator` | always | Întreabă utilizatorul când răspunsul schimbă acțiunea (conturi de test, scope neclar, acțiune riscantă). Card cu `options`, așteaptă max 2 min, apoi continuă cu `default_assumption`. |
| 2 | `auth_profiles` | always | Identități salvate pentru testare access-control (IDOR/BOLA/privesc): `save`, `from_context`, `list`, `delete`. Apoi `repeater(action='matrix', ...)`. Valorile rămân locale. |
| 3 | `bash` | ask | Comenzi shell; allowlist pentru comenzi inofensive, denylist pentru distructive; `execution_timeout=120`, `max_output_bytes=16000`. |
| 4 | `collaborator` | always | Callback-uri OOB (interactsh / server propriu): `new_payload`, `poll`, `get`; DNS+HTTP/S; pentru blind SSRF, XXE, command injection, SSTI, blind XSS, DNS exfil. |
| 5 | `grep` | always | Caută regex recursiv cu ripgrep/grep; respectă `.gitignore`/`.xhackignore`; max 100 potriviri, 64 KB. |
| 6 | `hunt_map` | always | Harta programului: `brief` (scope, priority, rules, notes, ce s-a testat, coverage, endpoints netestate), `mark` (marchează fiecare verificare), `suggest`. Agentul nu poate schimba regulile utilizatorului. |
| 7 | `log_vulnerability` | always | Înregistrează/verifică/rapoartează vulnerabilități: `log`, `update`, `verify`, `report`; reproducere automată (`http` replay payload+control, `oob`, `browser`, `manual`); scor CVSS v4.0 consistent cu severitatea; CWE; proof. |
| 8 | `memory` | always | Memoria pe termen lung a proiectului (încărcată la start): `list`, `read`, `add`, `update`, `delete`; tipuri decision/preference/fact/reference. |
| 9 | `read_file` | always | Citește fișiere pe interval (`offset`, `limit`), cap 64 KB; deschide și imagini (PNG/JPG etc.). |
| 10 | `recon_inventory` | always | Urmărește suprafața de atac în timp: `programs`, `info`, `create_program`, `update_program`, `run_now`, `run_status`, `stop_run`, `runs`, `diff`, `map_surface`, `probe_endpoints`, `js_hunt`; găzduiește și brief-ul `full_hunt`. |
| 11 | `search_replace` | ask | Editare fișiere cu blocuri `<<<<<<< SEARCH / ======= / >>>>>>> REPLACE`, potrivire fuzzy 0.9, backup opțional. |
| 12 | `skill` | always | Încarcă instrucțiunile complete ale unui skill din catalogul de skills. |
| 13 | `todo` | always | Management task-uri: `read` / `write` cu lista completă; `scope='session'` sau `'project'`. |
| 14 | `workflow` | always | Metodologii de testare ca graf: `list`, `get`, `create`, `run` (`guided`/`auto`), `advance`, `status`, `approve`, `update`. |
| 15 | `write_file` | ask | Creează/suprascrie fișiere; max 64 KB, creează directoarele părinte. |
| 16 | `url_scraper` | ask | Fetch URL: text curățat / HTML brut / JSON / XML / CSV / PDF; redare JS `auto`/`always` cu browser headless; max 150 KB, 50/sesiune. |
| 17 | `internet_search` | ask | Căutare web (DuckDuckGo), SafeSearch moderate, max 100 rezultate, 25 căutări/sesiune. |
| 18 | `powershell` | ask | Comenzi PowerShell pe Windows (cmdleturi, registry, WMI, AD); `execution_policy="Bypass"`, allowlist/denylist extinse. |
| 19 | `bug_hunt` | ask | Automatizare browser AI (V2): `start_and_observe`, `auto_recon` (observă + headere + cookies + screenshot + JS links/secrets + endpoint discovery), `navigate`, `click`, `type`, `fill_fields`, `observe`, `screenshot`, `get_source`, `get_source_section`, `search_source`, `execute_js`, `analyze_network`, `run_plan`, `fuzz_form`, `solve_captcha`, `set_auth_context`, `diff_auth_contexts`, `record_finding`. Browser integrat în aplicație (Playwright/Chromium/CloakBrowser/Chrome propriu). |
| 20 | `cohunter` | always | Echipa de CoHunteri persistenți: `create`, `edit`, `delete` (confirm=true), `list`, `status`, `use` (dispatch), `send`/`message`/`ping`, `post`/`board`, `pause`/`resume`/`stop`, `remember`. |
| 21 | `js_hunt` (`js_hunter` în prompturi) | always | Inspecție JS și secrete: `list_js`, `read_js` (offset/limit), `scan_secrets`, `scan_text`, `extract_endpoints`, `get_finding`; reguli pentru cloud/SaaS/crypto/DB/webhooks/JS/entropy; LinkFinder regex. |
| 22 | `repeater` | ask | Bench HTTP stil Burp pentru un request capturat/importat: `import_request`, `list_captures`, `get_capture`, `replay`, `matrix` (replay ca fiecare profil auth + anonim, compară răspunsurile); cap răspuns 256 KB. |
| 23 | `soc` | ask | Security Operations Center autonom: `start/stop/pause/resume`, `status/dashboard`, `discover/baseline/scan_now`, `set_interval/set_threat_...`; monitorizare și triaj. |
| 24 | `cloud` | always | Audit cloud + incident response / log hunting (AWS, Azure/Entra/M365, GCP, Kubernetes, loguri custom): `detect`, `whoami`, `inventory`, `assess` (CSPM/Prowler/Steampipe), `logs`, `parse`, `chain`, `report`. Read-only implicit; containment cere `read_only=False` + `approve_write=True`. |
| 25 | `mcp` | ask | Client MCP + testare de securitate a serverelor MCP: `connect`, `list_tools`, `list_resources`, `read_resource`, `list_prompts`, `get_prompt`, `call_tool`, `check_rugpull`, `save`. |
| 26 | `background_task` | ask | Rulează comenzi în background / sincron / install / status / output / wait / batch; rutare WSL/Linux/Windows; `command` obligatoriu pentru `run`/`execute`. |
| 27 | `launch_agent` | ask | Lansează sub-agenți autonomi: `recon`, `scanner`, `exploit`, `full_hunt`, `custom` (cu `custom_prompt`), `explore` (read-only, ieftin); `background`, `wait`, `timeout`; raportul revine ca rezultat. |
| 28 | `apk_analyze` | ask | Analiză statică APK (androguard / lief): manifest, certs, permissions, components, secrets, urls, native_libs (.so), decompile; artefacte în `<workdir>/mobile-analysis/<apk>_<sha8>/`. |
| 29 | `ipa_analyze` | ask | Analiză statică iOS `.ipa`: Info.plist, entitlements, ATS, URL schemes, provisioning profile, Mach-O, secrets, frameworks. |
| 30 | `adb_control` | ask | Control dispozitiv ADB (descarcă platform-tools ~15 MB): `setup`, `devices`, `install`, `uninstall`, `shell`, `logcat`, `pull`/`push`, `dumpsys`, `list_packages`, `package_info`. |
| 31 | `frida_run` | ask | Instrumentare runtime Frida: `version`, `push_server` (frida-server pe Android rootat), `list_processes`, ... |
| 32 | `mobile_setup` | ask | Bootstrap stack mobile: `pip_packages` (androguard, lief, frida-tools, apkleaks, asn1crypto, pyaxmlparser), `platform_tools`, `jadx`, `frida_server`. |
| 33 | `shell` | ask | Comandă shell cu selecție automată de backend (Git Bash / WSL bash / PowerShell / bash nativ / cmd.exe), rutare după forma comenzii; returnează `routing_reason`. |
| 34 | `install_tool` | ask | Instalează unelte lipsă prin package manager (scoop/winget/choco/brew/apt/dnf/pacman etc.). |
| 35 | `submit_plan` | ask | Doar în Plan mode: trimite planul complet cu pași ordonați pentru aprobare; după aprobare iese din Plan mode și îl execută. |

## Alte unelte menționate în prompturi dar neincluse în config-ul `sdada`

- `list_tools`, `list_resources`, `read_resource`, `list_prompts`, `get_prompt`, `call_tool` — acțiuni MCP expuse intern.
- `analyze_security`, `run_plan`, `fuzz_form`, `solve_captcha`, `record_finding`, `diff_auth_contexts` — acțiuni ale `bug_hunt` (nu unelte separate).
- `ls` / `LS tool` — menționat în promptul de context, dar nu există în config-ul `sdada`.

## Notă

`LEGGIMI.txt` spune că cele 46 de „skill-uri” din dashboard-ul web `app.xhack.io` rămân în contul XHack și nu sunt fișiere descărcabile. În arhiva oficială 4.0.1 nu există foldere de skills/exploituri; `skill_paths = []` în config.
