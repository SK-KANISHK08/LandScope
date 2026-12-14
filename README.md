# LANDSCOPE AI
**AI-Powered Pre-Acquisition Land Intelligence, Risk Assessment & Infrastructure Impact Simulation Platform**

LANDSCOPE AI is a pre-acquisition decision-support platform designed for government departments and infrastructure planning authorities. It identifies potential land record discrepancies, ownership conflicts, spatial parcel overlaps, and social/environmental impacts before land acquisition begins.

> **Decision-Support Advisory Notice:** LANDSCOPE AI provides analytical decision support only. It does **not** establish legal land ownership, authorize acquisition, or issue statutory environmental/social clearances.

---

## Core Capabilities
1. **Role-Based Access Control (RBAC):** JWT-authenticated backend enforcement for 5 official roles (*Administrator*, *Project Planner*, *Land Records Officer*, *GIS Officer*, *Department Reviewer*).
2. **Infrastructure Project Registry:** Full CRUD persistence with independent locations, coordinates, corridor widths, and budgets.
3. **Document Investigation & OCR:** Supports PDF, JPG, JPEG, and PNG uploads with OpenCV image preprocessing, Tesseract OCR, structured field extraction, cross-record mismatch detection, and mandatory human officer verification.
4. **Land Relationship Intelligence:** NetworkX graph linking parcels, survey numbers, recorded claimants, documents, inconsistencies, and department observations.
5. **Interactive Spatial GIS Map:** React Leaflet workspace with Standard Street and Satellite layers, 13 controllable GIS overlays, survey/parcel/village search, polygon inspection, distance measurement, GeoJSON import, and project-isolated `fitBounds`.
6. **Road Routing & Corridor Simulation:** OpenStreetMap Nominatim geocoding, OSRM real road-network routing, configurable metric corridor buffering (`Shapely` + `pyproj`), Scenario A/B/C spatial parcel intersection, and adjustable multi-criteria scoring.
7. **Explainable Risk, Social & Environmental Analysis:** Rule-based evidence scoring paired with a clearly labelled synthetic Scikit-learn benchmark classifier, household/livelihood screening, and hydrological/ecological overlap matrices.
8. **15-Department Review Workflow & PDF Reports:** Dedicated workflows across 15 infrastructure/revenue/environment departments, evidence-backed recommendations, and downloadable ReportLab PDF reports.

---

## Quick Start (Windows PowerShell)

### 1. Start the FastAPI Backend
```powershell
cd backend
.\venv\Scripts\activate
uvicorn app.main:app --reload --port 8000