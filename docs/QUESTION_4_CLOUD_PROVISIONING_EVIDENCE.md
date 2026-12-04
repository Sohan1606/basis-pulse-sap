# Question 4 - Cloud Provisioning Evidence (honest statement)

*Prepared for the Team VEGAH assessment. This document deliberately separates verified experience from claims, and provides evidence templates - no fabricated screenshots, URLs, logs, or credentials.*

## 1. My previous verified application deployment experience

| Project | Platform | What was deployed | Evidence I can manually collect |
|---|---|---|---|
| Cloud Complaint Management System | **Render** | Web service + PostgreSQL | Render dashboard URL, service logs, deploy history - collect manually |
| Sentinel (AI code review) | **Vercel** (frontend) + containerized backend elsewhere | React frontend deployment | Vercel project URL, deployment logs - collect manually |
| LastKey (zero-knowledge encryption) | **Vercel** / static hosting | Frontend + crypto logic | Vercel deployment URL and build logs - collect manually |
| Multiple projects | **Docker / Docker Compose** with **PostgreSQL** | Local containerized apps with DB integration | `docker compose ps`, logs, local URLs (this repo demonstrates the same locally) |

These are **application hosting** deployments (PaaS for web apps / containers), **not** SAP workload provisioning.

## 2. Application hosting vs SAP workload provisioning - the difference

- **Application hosting** (Render/Vercel/Docker): you deploy *your own* application code to a general-purpose runtime. No SAP license, no SAP kernel, no SAP Basis layer.
- **SAP workload provisioning**: installing/configuring an actual SAP system (S/4HANA, ECC, HANA DB, Cloud Connector, BTP subaccount) on cloud infrastructure (AWS/Azure/GCP/Oracle Cloud/SAP CAL). This requires SAP licenses or paid cloud resources and SAP-specific provisioning tooling.

This local project is **neither**: it is a self-contained local platform. It does **not** provision any cloud VM, and it does **not** install SAP.

## 3. Evidence I must collect manually (templates - fill with REAL data only)

### Render
- [ ] Service URL: `https://<service-name>.onrender.com` (paste the real one)
- [ ] Screenshot of Render dashboard -> Service -> Events/Logs (capture yourself)
- [ ] Deploy log excerpt showing a successful deploy (timestamp visible)

### Vercel
- [ ] Project URL: `https://<project>.vercel.app`
- [ ] Screenshot of Vercel dashboard -> Deployments (production deployment, timestamp)
- [ ] `vercel --prod` output or build log excerpt

### Docker + PostgreSQL (this project)
- [ ] `docker compose ps` output (from `scripts/windows/collect-evidence.ps1`)
- [ ] `GET /api/v1/health` JSON showing `database: up`
- [ ] This repo's CI run (GitHub Actions) building images

## 4. Why the local project is NOT SAP workload provisioning

1. It runs entirely on the laptop (Docker Desktop/WSL2); zero cloud resources are created; zero billable resources.
2. No SAP software is installed; the "SAP" events are synthetic and labelled `SIMULATED_SAP_ERP_WORKLOAD` (see `docs/SAP_INTEGRATION_BOUNDARY.md`).
3. A Cloudflare Quick Tunnel / Tailscale (optional, documented separately) only exposes a *local* port through an edge relay - it does **not** provision a cloud VM. The tunnel - cloud provisioning distinction is documented in `docs/TECHNICAL_DECISIONS.md`.

## 5. What genuine SAP workload provisioning would require in the future

- An SAP license (or SAP CAL / trial tenant) and a cloud account with billing enabled (AWS/Azure/GCP/Oracle) - all outside the -0 budget of this assessment.
- SAP installation media via SWPM, SAP HANA DB installation, application server install, post-install (SICK, config), Cloud Connector pairing to a BTP subaccount.
- Evidence then: installation logs, `sapcontrol`/`hdbnameserver` status, SLICENSE, BTP cockpit screenshots, Cloud Connector connection map.

## 6. Free no-credit-card options that were checked

- **SAP BTP Trial** - free with SAP account, no card, but availability is intermittent (SAP has paused trial sign-ups at times). Verified by checking developers.sap.com at build time; adapter seam is ready in this repo.
- **SAP Cloud Connector** - free download, runs locally, needs a paired BTP subaccount.
- **Render free tier / Vercel hobby tier** - free for app hosting (already used in past projects); they cannot host SAP workloads.
- **Cloudflare Quick Tunnel** (`cloudflared tunnel --url`) - free, no account needed for quick tunnels; exposes local services only.
- No free tier of AWS/Azure/GCP/Oracle provides a usable VM without a credit card on file.

**Conclusion for Question 4**: verifiable evidence = Render/Vercel deployment URLs + logs + screenshots (collected manually from my existing projects) + this repo's local Docker/PostgreSQL evidence. Genuine SAP cloud provisioning is documented as future work requiring licenses/billing, and is honestly not claimed.
