# Screenshots Checklist – LANWatch Project

Use this checklist to capture all required proof-of-work screenshots for submission.

---

## A. IBM Bob – Prompt & Code Generation

- [ ] **A1** – Screenshot of the master project prompt pasted into IBM Bob's chat interface  
  _Caption: "LANWatch project specification submitted to IBM Bob for code generation"_

- [ ] **A2** – Screenshot of IBM Bob actively generating code (e.g., one of the blueprint modules or templates being written)  
  _Caption: "IBM Bob generating the Flask scanner module with ARP scan logic"_

- [ ] **A3** – Screenshot showing the full project file tree in IBM Bob's workspace explorer  
  _Caption: "Complete LANWatch project structure created by IBM Bob"_

---

## B. Debugging in IBM Bob

- [ ] **B1** – Screenshot of an error message (runtime or syntax) appearing in IBM Bob  
  _Caption: "Runtime error detected during initial app startup – ImportError / missing module / route conflict"_

- [ ] **B2** – Screenshot of IBM Bob's explanation and fix for the error  
  _Caption: "IBM Bob diagnosing and correcting the error (apply_diff / search_and_replace being applied)"_

- [ ] **B3** – Screenshot of the app running successfully after the fix  
  _Caption: "LANWatch running successfully after IBM Bob's automated debugging"_

---

## C. Tests Passing

- [ ] **C1** – Screenshot of terminal showing `pytest` running  
  _Caption: "pytest test suite executing against LANWatch"_

- [ ] **C2** – Screenshot of all tests **PASSED** with no failures  
  _Caption: "All pytest tests passing – subnet validation, vendor lookup, auth routes, trust logic, scan diff, CSV export, demo mode"_

---

## D. App Running – All Key Pages

- [ ] **D1 – Login page** (`/auth/login`)  
  _Caption: "LANWatch login screen – secure authentication with hashed passwords"_

- [ ] **D2 – Consent screen** (`/auth/consent`)  
  _Caption: "Authorized-use consent screen (mandatory before first scan)"_

- [ ] **D3 – Dashboard** (`/`)  
  _Caption: "LANWatch dashboard with stat cards and 4 Chart.js charts"_

- [ ] **D4 – Devices inventory** (`/devices/`)  
  _Caption: "Device inventory showing IP, MAC, vendor, trust status, online/offline"_

- [ ] **D5 – Device detail + Timeline** (`/devices/<id>`)  
  _Caption: "Device detail page with activity timeline"_

- [ ] **D6 – Topology map** (`/topology`)  
  _Caption: "Network topology map with vis-network, devices colored by trust"_

- [ ] **D7 – Alerts** (`/alerts/`)  
  _Caption: "Alert management page with severity badges"_

- [ ] **D8 – Scan history** (`/scans/`)  
  _Caption: "Scan history list with timestamps and device counts"_

- [ ] **D9 – Scan diff** (`/scans/<id>`)  
  _Caption: "Scan detail view showing change diff (new/missing/IP-changed devices)"_

- [ ] **D10 – PDF report** (download from `/reports/pdf`)  
  _Caption: "Generated PDF report opened in PDF viewer showing inventory table"_

- [ ] **D11 – DEMO MODE banner** (visible in sidebar)  
  _Caption: "Demo mode banner active – app running without real LAN access"_

---

## E. IBM Cloud Deployment

- [ ] **E1** – Terminal showing `ibmcloud ce application create` command executed  
  _Caption: "Deploying LANWatch to IBM Cloud Code Engine"_

- [ ] **E2** – Terminal showing the **live public URL** from `ibmcloud ce application get`  
  _Caption: "LANWatch successfully deployed – public URL obtained"_

- [ ] **E3** – Browser screenshot of the **live public URL** showing LANWatch dashboard  
  _Caption: "LANWatch live on IBM Cloud Code Engine"_

---

## F. GitHub Repository

- [ ] **F1** – GitHub.com screenshot of the public LANWatch repository  
  _Caption: "LANWatch source code on GitHub – public repository"_

- [ ] **F2** – GitHub repository showing all project files in the file tree  
  _Caption: "Complete project structure visible on GitHub"_
