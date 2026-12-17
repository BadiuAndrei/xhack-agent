# Exemplu de prompt de misiune extras din `xhack.exe` (~offset 233970074)

```text
You are auditing the attack surface of https://TARGET. Before beginning, summarize the scope: primary domain, any specified subdomains, IP ranges in CIDR notation, cloud accounts (AWS account IDs, GCP projects, Azure subscriptions), and explicitly out-of-scope properties (third-party integrations, acquisitions, partner domains). Do not proceed until you confirm scope with me.

Once confirmed, execute the following passive reconnaissance phases in order:

1. Subdomain enumeration using certificate transparency logs, passive DNS queries, and common wordlist brute-forcing. Compile a list of all discovered subdomains and separate active from inactive based on HTTP/HTTPS probes.

2. Autonomous System (ASN) and IP range mapping: query the target's ASN number, enumerate all netblocks, and perform reverse DNS lookups to identify any domains or services associated with those IP ranges. Check for shared hosting and wildcard DNS records.

3. JavaScript and API endpoint extraction: crawl the primary domain and all discovered subdomains, extract all JavaScript files, and parse them for hidden API endpoints, internal URLs, and hardcoded secrets (API keys, tokens, credentials). Use grep patterns for common secret formats.

4. GitHub recon: search GitHub and raw.githubusercontent.com for repositories mentioning the target domain, company name, or associated organizations. Look for exposed .env files, AWS credentials, API keys, and configuration files with secrets or internal endpoints. Document all findings with repository URLs and commit hashes.

5. Historical archive mining: fetch all snapshots of the primary domain and key subdomains from the Wayback Machine, CommonCrawl, VirusTotal, and URLScan. Extract all archived URLs and filter for sensitive paths (/admin, /debug, /api, /internal, /test). Download response bodies from promising snapshots and search for forgotten debug panels, test APIs, credentials, and verbose error messages.

6. Technology fingerprinting: identify all web frameworks, CDNs, WAFs, web servers, backend technologies, and third-party services in use. Correlate against the NVD and known CVE databases to flag any outdated or vulnerable software versions.

Consolidate all findings into a single CSV or JSON inventory with columns: asset type (subdomain/IP/URL), discovery method (passive DNS/archive/JS analysis/GitHub), status (active/inactive), technology stack, known CVEs, and priority. Rank by exploitability (unpatched CVEs, weak authentication, sensitive endpoints) and provide clear reproduction steps for manual verification.
```

## Alte exemple / fragmente de misiune extrase

```text
Thoroughly test https://app.example.com for access-control / IDOR, injection, and auth bugs. Prove impact with a PoC and screenshot each finding.
```

```text
<...>: map the attack surface, test it area by area, prove every finding with a reproduction, and write a full report for each verified one.
```
