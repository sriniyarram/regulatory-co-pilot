# Regulatory Co-Pilot for Banks — Simple Workflow Guide

## 1. What this application does
This application shows how a bank can use an AI-assisted compliance workspace to:
- review new regulations,
- identify missing controls,
- create remediation work orders,
- explain decisions with audit evidence.

## 2. Functional flow
1. The user opens the dashboard.
2. The dashboard shows current regulation volume, open work orders, and risk gaps.
3. The regulation explorer lists active and draft regulations.
4. The gap analysis panel highlights missing or weak controls.
5. The work order board turns those gaps into action items.
6. The AI assistant answers questions and suggests next steps.
7. The audit trail records key actions for review and evidence.

## 3. Simple English explanation for others
You can explain it like this:

> This is a compliance assistant for banks. It helps teams understand new rules, find gaps in controls, create action items, and keep a clear record of every decision.

## 4. Demo flow for a presentation
Use this order during a demo:
1. Open the dashboard and explain the main metrics.
2. Show the regulation explorer and explain incoming obligations.
3. Highlight a high-risk gap in the gap analysis section.
4. Show how that gap becomes a work order.
5. Ask the AI assistant a question such as "What is the highest risk item?"
6. Show the audit trail to prove that the actions are tracked.

## 5. Technical stack used in this MVP
- Frontend: HTML, CSS, JavaScript
- Backend: Python standard library HTTP server
- Data: JSON mock data
- Runtime: local web app served on port 8000

## 6. Why this MVP is useful
This version is not a full enterprise platform yet, but it demonstrates the core experience:
- compliance visibility,
- workflow creation,
- AI support,
- auditable actions.

## 7. How to run the app
Run this command in the project folder:

```bash
python app.py
```

Then open:

```text
http://127.0.0.1:8000/
```
