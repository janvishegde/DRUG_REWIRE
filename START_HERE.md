# ✅ REWIRE Sprint Kickoff Complete — June 20, 6 PM

## 🎯 What Just Happened

You now have a **fully mock-first infrastructure** that lets you and your friend work in parallel with **zero blocking**. The entire 72-hour sprint is prepped and ready to execute.

---

## 📦 What Was Built (For You)

### **Core Files Created**
```
C:\Users\janvi\BIO-REWIRE\
├── gat_model.py                    (GAT training skeleton for Person A)
├── assemble_pairs.py               (pairs.csv generator for Person A)
├── gat_inference.py                (Mock → Real GAT scoring layer)
├── SPRINT_GUIDE.md                 ⭐ YOUR MAIN REFERENCE
├── PERSON_A_GUIDE.md               (Share with your friend)
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── RSVRadarChart.jsx       (4-metric radar chart)
│   │   │   ├── NetworkVisualization.jsx (Cytoscape PPI graph)
│   │   ├── api.js                      (Updated with GAT endpoints)
│   ├── package.json                    (Added recharts, cytoscape)
│   └── vite.config.js                  (Proxy configured ✓)
│
└── api.py                          (Ready for GAT endpoint integration)
```

### **Dependencies Installed**
✅ Python: torch, torch-geometric, fastapi, uvicorn, scikit-learn, python-multipart  
✅ Frontend: recharts, cytoscape, cytoscape-cose-bilkent

### **What Works Right Now**
- ✅ Backend API (8000) — `/api/meta`, `/api/analyze`, `/api/gat-analyze` (mock), `/api/gat-status`
- ✅ Frontend (5173) — Page loads, sidebar, disease selector
- ✅ Mock data flow — Realistic fake GAT scores for testing
- ✅ Vite proxy — Frontend calls transparently routed to backend

---

## 🚀 Your Next Steps (Today/Tonight)

### **For You (Person B+C)**
1. **Read**: `SPRINT_GUIDE.md` (section-by-section, follow phases 1-6)
2. **Phase 1** (1.5 hrs): Start backend API, verify running
3. **Phase 2** (1 hr): Start frontend, verify page loads
4. **Phase 3** (2 hrs): Test all endpoints in browser
5. **Phase 4** (2.5 hrs): Wire frontend to real endpoints
6. **Phase 5** (2.5 hrs): Build radar chart + network viz
7. **Phase 6** (1.5 hrs): Polish, screenshot, record demo

### **For Your Friend (Person A)**
1. **Read**: `PERSON_A_GUIDE.md` (3-step pipeline)
2. **Saturday AM**: Run `python assemble_pairs.py` → creates `pairs.csv`
3. **Saturday Afternoon**: Run `python gat_model.py` → trains model
4. **Sunday AM**: Verify `final_model.pt` loads correctly
5. **Monday AM**: Deliver AUROC metrics for report Chapter 4

---

## 📋 Timeline at a Glance

| Time | Person A (Model) | You (Frontend) | Status |
|------|------------------|----------------|--------|
| **Sat AM** | Assemble pairs.csv | Start backend API | ⚠️ A blocks B until pairs.csv done |
| **Sat PM** | Train GAT model | Build frontend (mock) | ✅ Run in parallel |
| **Sun AM** | Tune model | Integrate endpoints | ✅ No blocking |
| **Sun PM** | Finalize model | Build visualizations | ✅ No blocking |
| **Mon AM** | Report Chapter 4 | Report Chapters 2,3,5 + test | ✅ Final integration |
| **Mon 12 PM** | **SUBMIT** | **SUBMIT** | ✅ Done |

---

## 🔄 Communication Checkpoints

**After pairs.csv (Saturday AM)**
- A: "pairs.csv ready"
- You: ✓ (don't need to wait, using mocks)

**After final_model.pt (Sunday PM)**
- A: "Model trained, AUROC = X"
- You: Restart backend, real scores appear automatically

**Monday AM**
- Both: Proofreading + final prep

---

## 🎯 Success Criteria (End of Day 2)

### **Absolute Must-Have**
- [ ] Backend runs without errors (port 8000)
- [ ] Frontend loads (port 5173)
- [ ] Cosine endpoint returns ranked drugs
- [ ] Disease query takes <10 seconds
- [ ] Radar chart renders
- [ ] Demo screenshots captured
- [ ] Screen recording saved (fallback)

### **Strong-to-Have**
- [ ] Network visualization works
- [ ] Real GAT model integrated (Person A delivers)
- [ ] All CSS polished

### **If Person A's Model Fails**
- ✅ Cosine-only baseline is submission-ready
- ✅ Document honestly in Chapter 4
- ✅ Still a valid, working submission

---

## 📖 Key Documents

**You should read**:
1. **SPRINT_GUIDE.md** — Phases 1-6 with exact commands
2. **PERSON_A_GUIDE.md** — Forward to your friend immediately

**You'll reference**:
- **README.md** — Original architecture overview
- **REWIRE_2Day_Sprint_Plan.docx** — Official brief (in Downloads folder)
- **eval_metrics.json** — Person A's AUROC output (for report)

---

## 🔧 Quick Reference

### **Start Backend**
```powershell
cd C:\Users\janvi\BIO-REWIRE
python api.py
# Visit: http://localhost:8000/docs
```

### **Start Frontend**
```powershell
cd C:\Users\janvi\BIO-REWIRE\frontend
npm run dev
# Visit: http://localhost:5173
```

### **Test Endpoints**
```javascript
// In browser console:
fetch('/api/meta').then(r => r.json()).then(d => console.log(d))
fetch('/api/gat-status').then(r => r.json()).then(d => console.log(d))
```

### **When Model Ready**
```powershell
# Person A delivers: final_model.pt + eval_metrics.json
# You: Restart backend
python api.py
# Works automatically, no code changes
```

---

## 💡 Pro Tips

1. **Use Firefox DevTools** for network tab — see all API calls
2. **Keep two terminals open** — one for backend (8000), one for frontend (5173)
3. **Use mock data aggressively** — network viz can use hardcoded node lists initially
4. **Version control** — `git add .` frequently, easy rollback if something breaks
5. **Slack your friend** — Let them know when you've hit each milestone

---

## 🚨 If You Get Stuck

### **"API returns 404"**
→ Check backend is running on 8000 (`python api.py`)

### **"Frontend won't load"**
→ Check frontend on 5173 and look at console errors (F12)

### **"Visualization doesn't render"**
→ Check browser console for errors, verify data structure

### **"Out of time"**
→ Ship with screen recording. Still valid submission!

### **"Person A's model not ready"**
→ Use cosine-only baseline. Document in report. Still valid!

---

## 📊 Final Checklist (Monday Before Submission)

### **Code**
- [ ] No debug print statements
- [ ] All endpoints tested
- [ ] Model loads without errors
- [ ] Git commit with message "Final submission"
- [ ] GitHub tagged v1.0

### **Demo**
- [ ] Backend + frontend both run
- [ ] Disease query returns results <10 sec
- [ ] Radar chart visible
- [ ] Network graph renders (if implemented)
- [ ] Screenshots saved
- [ ] Screen recording saved

### **Report**
- [ ] All 5 chapters present
- [ ] Abstract exactly 4 paragraphs
- [ ] Numbers match eval_metrics.json
- [ ] Figures have captions below
- [ ] Tables have captions above
- [ ] IEEE references complete
- [ ] PDF exports without errors
- [ ] All author info filled in

### **Submission**
- [ ] GitHub tagged v1.0 with clean commit
- [ ] Report uploaded
- [ ] Demo recording uploaded
- [ ] All deliverables in one place
- [ ] Submitted before 11:59 PM Monday

---

## 🎉 You're Ready!

Everything is prepared. The infrastructure is mock-first and unblocking. Your friend has a clear path for Person A work. You have a phase-by-phase guide.

**All that's left is execution.** 

### **Starting Now:**
1. Open `SPRINT_GUIDE.md` 
2. Follow **Phase 1: Backend Setup** (1.5 hours)
3. Progress through phases methodically
4. Share `PERSON_A_GUIDE.md` with your friend

---

## 📞 Questions?

Everything is documented in the guides. Most issues are also covered in "Troubleshooting" sections.

**If truly stuck**: Refer to SPRINT_GUIDE.md → Search for your issue → Fix probably listed there.

---

**Good luck! You've got this. Ship it! 🚀**

*— Your AI Programming Assistant*
