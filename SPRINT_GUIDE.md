# REWIRE Sprint Implementation Guide
## 72-Hour Solo Execution Plan (June 20-22, 2026)

### 📋 Overview
You're building the **Frontend + API Integration** (Person B+C) while your friend works on **GAT Model Training** (Person A).

**Mock-First Strategy**: Frontend works immediately with realistic mock data. When your friend delivers `final_model.pt`, you swap in real scores with zero blocking.

---

## 🚀 IMMEDIATE SETUP (30 minutes)

### 1. Verify Python dependencies
```powershell
cd C:\Users\janvi\BIO-REWIRE
pip list | findstr "torch fastapi uvicorn scikit-learn"
```

✓ You should see: torch, torch-geometric, fastapi, uvicorn, scikit-learn, python-multipart

### 2. Verify frontend dependencies  
```powershell
cd frontend
npm install
```

✓ Should install recharts, cytoscape, cytoscape-cose-bilkent

---

## 📂 File Structure Created For You

| File | Purpose |
|------|---------|
| `gat_model.py` | GAT training skeleton (Person A runs this) |
| `assemble_pairs.py` | pairs.csv assembly script (Person A kickoff) |
| `gat_inference.py` | GAT scoring + mocking (mock-first strategy) |
| `frontend/src/components/RSVRadarChart.jsx` | 4-metric radar visualization |
| `frontend/src/components/NetworkVisualization.jsx` | Cytoscape PPI graph |
| `frontend/src/api.js` | Updated with GAT endpoints |
| `frontend/package.json` | Added visualization deps |

---

## 🔄 Communication Points with Person A

### **Day 1 Morning (Shared Kickoff)**
- Your friend runs: `python assemble_pairs.py`
- Output: `pairs.csv` (delivered to you)
- You: Copy to repo root, verify file exists

### **Day 1-2 (Parallel Work)**
- Person A: Training GAT on pairs.csv
- You: Build frontend + API integration (non-blocking)
- **Touchpoint**: Person A may test your mock `/api/gat-analyze` endpoint to ensure it works

### **Day 2 Evening (Integration)**
- Person A delivers: `final_model.pt` + `eval_metrics.json`
- You: Restart backend API
- Result: Real GAT scores automatically replace mocks (zero code changes needed)

---

## 🎬 WORKFLOW — What To Do Today

### **PHASE 1: Backend Setup (1.5 hours)**

#### 1.1 Update api.py to include GAT endpoints
Add this to the **end** of `api.py` (before `uvicorn.run`):

```python
# ── Add GAT endpoints ────────────────────────────────
from gat_inference import add_gat_endpoints

add_gat_endpoints(app)

print("✓ GAT endpoints registered")
```

#### 1.2 Test backend startup
```powershell
cd C:\Users\janvi\BIO-REWIRE
python api.py
```

Expected output:
```
Composition data loaded: 50 drugs, matrices: feat=True, sim=True, dis=True
PPI graph ready: 16201 nodes
Loading PPI graph (this takes a moment)…
✓ GAT endpoints registered
INFO:     Uvicorn running on http://localhost:8000
```

Visit **http://localhost:8000/docs** to see all endpoints (should include `/api/gat-analyze` and `/api/gat-status`)

✅ **Checkpoint**: Backend running, mock endpoints live

---

### **PHASE 2: Frontend Setup (1 hour)**

#### 2.1 Install dependencies
```powershell
cd C:\Users\janvi\BIO-REWIRE\frontend
npm install
```

#### 2.2 Start Vite dev server
```powershell
npm run dev
```

Expected output:
```
  VITE v8.0.12  ready in 123 ms

  ➜  Local:   http://localhost:5173/
  ➜  press h to show help
```

#### 2.3 Test in browser
Open **http://localhost:5173/**

Expected:
- Page loads with sidebar
- Disease selector works
- "Ready to analyse" empty state shows
- ❌ **Do not worry** if API calls fail yet (backend may not be running)

✅ **Checkpoint**: Frontend running, page loads

---

### **PHASE 3: API Wiring (2 hours)**

#### 3.1 Test cosine endpoint (working)
Keep both backend (8000) and frontend (5173) running.

In browser console (F12 → Console):
```javascript
fetch('/api/meta').then(r => r.json()).then(d => console.log(d))
```

Expected: Returns `{ proteins, interactions, drugs_indexed, diseases }`

#### 3.2 Test analyze endpoint
```javascript
fetch('/api/analyze', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ disease: "Parkinson's Disease", top_k: 10 })
}).then(r => r.json()).then(d => console.log(d))
```

Expected: Returns ranked drugs with scores

#### 3.3 Test GAT endpoint (should return mocks for now)
```javascript
fetch('/api/gat-analyze', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ disease: "Parkinson's Disease", top_k: 10 })
}).then(r => r.json()).then(d => console.log(d))
```

Expected: Returns `{ disease, results, method: "gat_mock", status: "mock data..." }`

✅ **Checkpoint**: All endpoints responding correctly

---

### **PHASE 4: Frontend Integration (2.5 hours)**

#### 4.1 Connect to real endpoints
Update `frontend/src/App.jsx`:

Replace the `handleRun` function:
```jsx
const handleRun = useCallback(async () => {
  if (!selectedDisease) return
  setLoading(true); setError(null); setResults(null)
  try {
    // Try GAT first (real or mock), fall back to cosine
    const data = await fetchAnalyzeGAT(selectedDisease, topK)
    setResults(data)
  } catch (e) {
    setError(e.message)
  } finally {
    setLoading(false)
  }
}, [selectedDisease, topK])
```

#### 4.2 Display mock/real status
Add to the results section (in App.jsx, after results load):
```jsx
{results?.method && (
  <div style={{ fontSize: '12px', color: '#64748b', marginTop: '1rem' }}>
    {results.method === 'gat_mock' ? '🤖 Using mock GAT scores' : '✅ Using trained GAT model'}
  </div>
)}
```

#### 4.3 Test in browser
1. Open http://localhost:5173
2. Select "Parkinson's Disease" from sidebar
3. Click "Run analysis"
4. Wait ~2 seconds for results
5. Should see ranked drugs (with mock scores initially)

✅ **Checkpoint**: Frontend connects to backend, results display

---

### **PHASE 5: Visualizations (2.5 hours)**

#### 5.1 Add RSV Radar Chart
Update `frontend/src/components/ResultsTable.jsx` to show radar for selected drug:

```jsx
import RSVRadarChart from './RSVRadarChart'

// In the table row click handler:
const [selectedDrug, setSelectedDrug] = useState(null)

// Add below the table:
{selectedDrug && (
  <div style={{ marginTop: '2rem', padding: '1rem', backgroundColor: '#f1f5f9', borderRadius: '0.5rem' }}>
    <h3>{selectedDrug} RSV Profile</h3>
    <RSVRadarChart 
      drug={selectedDrug}
      metrics={selectedDrugMetrics}
    />
  </div>
)}
```

#### 5.2 Add Network Visualization
Update `frontend/src/components/NetworkTabs.jsx`:

```jsx
import NetworkVisualization from './NetworkVisualization'

// Add a "Network" tab:
<Tab label="PPI Network" icon="🔗">
  <NetworkVisualization
    drugName={selectedResult?.drug}
    targets={selectedResult?.targets || []}
    genes={networkData?.genes || []}
    edges={networkData?.edges || []}
  />
</Tab>
```

#### 5.3 Add mock network data (for now)
In `frontend/src/components/NetworkTabs.jsx`:

```jsx
// Mock network data until backend provides real edges
const mockNetworkData = {
  genes: ['SNCA', 'LRRK2', 'DJ1', 'PINK1', 'PARKIN', 'VCP', 'GBA'],
  edges: [
    { source: 'SNCA', target: 'LRRK2', weight: 0.8 },
    { source: 'LRRK2', target: 'DJ1', weight: 0.7 },
    { source: 'DJ1', target: 'PINK1', weight: 0.6 },
    // Add more...
  ]
}

// Use mock while /api/edges not ready
const networkData = mockNetworkData
```

✅ **Checkpoint**: Radar chart + network visualization render

---

### **PHASE 6: Polish & Testing (1.5 hours)**

#### 6.1 Verify all key features work
- [ ] Disease selector loads all 5 diseases
- [ ] Search/filter works
- [ ] "Run Analysis" returns results in <10 seconds
- [ ] Radar chart shows 4 metrics
- [ ] Network graph renders without errors
- [ ] Clicking drug shows its details
- [ ] Mock status indicator shows

#### 6.2 Screenshot working UI
```powershell
# In browser, take screenshot of:
# 1. Full page with results
# 2. Radar chart
# 3. Network visualization
# Save as: screenshot_working_demo.png
```

#### 6.3 Record screen demo (fallback)
Use built-in Windows Screenshot tool or free tool like OBS:
- Demo: Select disease → run analysis → see results
- Show radar chart
- Show network (if working)
- Duration: ~3 minutes
- Save: `demo_localhost.mp4`

✅ **Checkpoint**: Demo-ready, screenshots captured

---

## 🔄 When Person A Delivers final_model.pt

### **Integration Steps (15 minutes)**

1. **Person A drops**: `final_model.pt` + `eval_metrics.json` into repo root

2. **You**: Restart backend
   ```powershell
   # Stop current python api.py (Ctrl+C)
   python api.py
   # Automatically loads final_model.pt
   ```

3. **Verify real model loaded**:
   ```javascript
   // In browser console:
   fetch('/api/gat-status').then(r => r.json()).then(d => console.log(d))
   // Should show: model_available: true
   ```

4. **Test real scores**:
   - Refresh frontend
   - Run analysis again
   - Results should now show real GAT scores
   - Mock indicator disappears automatically

✅ **Zero code changes needed** — it just works!

---

## 📊 When To Check on Person A

### **Saturday (Day 1)**
- **2 hrs in**: pairs.csv should exist
  ```powershell
  ls pairs.csv  # Should show file
  wc -l pairs.csv  # Should show ~180 rows (30 pos + 150 neg)
  ```
- If missing → Person A is blocked, help debug

### **Saturday Afternoon**
- Person A should run: `python gat_model.py`
- You: Monitor progress (no output needed yet)

### **Sunday Morning**
- Person A should have: `final_model.pt` + `eval_metrics.json`
- Check file sizes exist:
  ```powershell
  ls final_model.pt eval_metrics.json
  ```

### **Sunday Afternoon**
- Integration test (see above)

---

## 🎯 Success Criteria (End of Day 2)

### **Must Have** ✅
- [ ] Backend running on port 8000
- [ ] Frontend running on port 5173
- [ ] Cosine endpoint returning results
- [ ] GAT mock endpoint responding
- [ ] Disease query returns results in <10 sec
- [ ] Radar chart renders
- [ ] Network visualization renders
- [ ] Screenshots captured
- [ ] Demo screen recording saved

### **Nice-to-Have**
- [ ] Network shows before/after rewiring
- [ ] Real GAT scores integrated (if Person A delivers model)
- [ ] Full CSS polish + animations

---

## 🚨 If Things Break

### **Backend won't start**
```powershell
# Check if port 8000 is in use
netstat -ano | findstr :8000
# Kill if needed:
taskkill /PID <PID> /F

# Try again:
python api.py
```

### **Frontend API calls fail**
1. Check backend is running: http://localhost:8000/docs
2. Check proxy in `vite.config.js` points to 8000
3. Check CORS is enabled in `api.py` ✓ (already done)

### **Visualization not rendering**
- Check console for errors (F12)
- Recharts issue → verify data structure
- Cytoscape issue → check nodes/edges format

### **Out of time?**
1. Prioritize: **Cosine ranking + results table** (already works)
2. Mock the visualizations with static HTML
3. Submit with screen recording as fallback

---

## 📝 Report Writing (Monday Morning)

You own **Chapters 2, 3, 5** + **Abstract**:

**Chapter 2** (Dataset):
- Real numbers: 16,201 nodes, 236,930 edges
- Drugs: 50 (or expand to 150-200 if you scale up)
- Diseases: 5 (or expand to 15-20)
- Include discrepancy note from sprint plan

**Chapter 3** (Architecture):
- RSV computation: 4D vector [ΔBC, ΔCM, ΔSG, ΔEN]
- GAT model: hidden=32, heads=4
- Scoring: 65% topology + 35% composition
- Diagram of pipeline

**Chapter 5** (Applications + Conclusion):
- Drug discovery acceleration
- Protein network rewiring as a biomarker
- Future: scale to full DrugBank, integrate with clinical trials

**Abstract** (4 paragraphs):
- Problem statement (drug repurposing challenge)
- Solution (network rewiring + GAT)
- Results (Tamoxifen/Nilotinib validations)
- Impact (SDG 3 alignment)

---

## ✨ You're Set!

**Right now**:
1. ✅ Files created
2. ✅ Dependencies ready
3. ✅ Endpoints mocked
4. ✅ Frontend scaffolded

**Your next move**:
- Start with **PHASE 1: Backend Setup** (run api.py)
- Then **PHASE 2: Frontend Setup** (npm run dev)
- Work through phases 3-6 systematically

**Share with Person A**:
- Ask them to run `python assemble_pairs.py` first
- They should know `gat_model.py` is ready for them
- When they have `final_model.pt`, you're done integrating

---

**Submission Checklist**:
- [ ] Repo has all files (git add .)
- [ ] GitHub tagged v1.0
- [ ] Demo recording saved
- [ ] Screenshot of working UI saved
- [ ] All chapters written
- [ ] Report as PDF
- [ ] Pre-submission checklist done (Section 6 of sprint plan)

**You've got this! 🚀**
