# REWIRE Sprint — Person A (GAT Model Training) Quick Start

## 📌 Your Mission
Train a Graph Attention Network (GAT) on drug-disease pairs to predict drug efficacy for a given disease. Output: `final_model.pt` + `eval_metrics.json`

**Timeline**: Saturday AM → Monday AM (48 hours with buffer)

---

## 🎯 3-Step Pipeline

### **STEP 1: Assemble pairs.csv** (Saturday morning, 2-4 hours)
Creates training dataset from DrugBank indications + negative sampling.

```powershell
cd C:\Users\janvi\BIO-REWIRE
python assemble_pairs.py
```

**Output**: `pairs.csv` with columns: `drug_idx, disease_idx, label, drug_name, disease_name`

**Target metrics**:
- ~30 positive pairs (known drug-disease indications)
- ~150 negative pairs (random 5:1 sampling)
- **Total**: ~180 pairs

**What to do if stuck**:
- pairs.csv needs to come from DrugBank approved indications
- For now, the script builds a mock version using known examples:
  - Nilotinib → Parkinson's
  - Imatinib → Parkinson's
  - Tamoxifen → Breast Cancer
  - Plus random negatives
- Expand this with real DrugBank data if you have access

**Validation**:
```powershell
# Check what was created:
head -5 pairs.csv
# Should show ~180 rows total
```

---

### **STEP 2: Train GAT Model** (Saturday afternoon + Sunday, 4-6 hours)
Trains the small GAT on pairs.csv and saves the model.

```powershell
python gat_model.py
```

**What happens**:
1. Loads drug RSV + disease DRS (pre-computed ✓)
2. Builds torch_geometric graph from pairs.csv
3. Initializes GAT model (32 hidden, 4 heads)
4. Trains for 50 epochs (~2-5 min on CPU)
5. Evaluates AUROC on same data
6. Saves `final_model.pt`

**Expected output**:
```
Epoch  10/50 | Loss: 0.6234
Epoch  20/50 | Loss: 0.4521
Epoch  30/50 | Loss: 0.3012
Epoch  40/50 | Loss: 0.2145
Epoch  50/50 | Loss: 0.1876
✓ AUROC: 0.7245
✓ Model saved to final_model.pt
```

**What AUROC means**:
- **≥ 0.70**: Great! Real model. Use in submission. ✅
- **< 0.70**: That's okay. Document as finding. Fall back to cosine-only baseline. ✅

**If AUROC looks wrong**:
- Check pairs.csv isn't all zeros
- Verify drug_rsv_matrix.npy + disease_drs.npy loaded correctly
- Try more epochs (edit EPOCHS in gat_model.py)

---

### **STEP 3: Verify Model Loads** (Sunday evening, 30 min)
Test that the trained model can be loaded by the backend.

```powershell
# Quick Python check:
python -c "
import torch
from gat_model import REWIRE_GAT
model = REWIRE_GAT(in_channels=8, hidden_dim=32, num_heads=4)
model.load_state_dict(torch.load('final_model.pt'))
print('✓ Model loads successfully')
"
```

**What happens next**:
- Backend (api.py) automatically detects final_model.pt
- Frontend tests `/api/gat-analyze` and gets real scores
- You're done! 🎉

---

## 📊 Files You'll Use

| File | What It Is | Status |
|------|-----------|--------|
| `drug_names.txt` | List of 50 drugs | ✅ Ready |
| `disease_names.txt` | List of 5 diseases | ✅ Ready |
| `drug_rsv_matrix.npy` | Pre-computed RSV (50 drugs × 4D) | ✅ Ready |
| `disease_drs.npy` | Pre-computed DRS (5 diseases × 4D) | ✅ Ready |
| `pairs.csv` | Training pairs (YOU CREATE) | 🔄 Step 1 |
| `gat_model.py` | Training script (ready to run) | ✅ Ready |
| `final_model.pt` | Trained model (YOU CREATE) | 🔄 Step 2 |
| `eval_metrics.json` | AUROC + metrics (auto-created) | 🔄 Step 2 |

---

## ⚠️ Key Success Criteria

### **Must-Have**:
- [ ] pairs.csv exists with ~180 rows
- [ ] gat_model.py runs without errors
- [ ] final_model.pt created (will be ~200-500 KB)
- [ ] eval_metrics.json shows AUROC value
- [ ] Person B (your teammate) can load the model

### **Nice-to-Have**:
- [ ] AUROC ≥ 0.70 (shows real learning)
- [ ] 3-4 training iterations with different hyperparameters
- [ ] Ablation study: compare with cosine-only baseline

---

## 🔄 Communication with Person B (Frontend)

**Saturday AM (After pairs.csv)**:
- Tell them: "pairs.csv is ready at C:\Users\janvi\BIO-REWIRE\pairs.csv"
- They don't need to wait — they're building with mocks

**Sunday Afternoon (After training)**:
- Tell them: "final_model.pt is ready"
- They restart backend, real scores appear
- Zero code changes needed

**Monday AM (Before submission)**:
- Share eval_metrics.json values for the report
- AUROC number goes into Chapter 4

---

## 🚀 Timeline (Realistic)

| Time | Task | Duration |
|------|------|----------|
| Sat 9 AM | Assemble pairs.csv | 2 hrs |
| Sat 11 AM | First gat_model.py run | 2 hrs |
| Sat 1 PM | Check results, tune | 1-2 hrs |
| Sat 3 PM | **BREAK/BUFFER** | 2 hrs |
| Sun 9 AM | Resume: more training iterations | 2 hrs |
| Sun 11 AM | Final model selected | 1 hr |
| Sun 12 PM | Verify model loads | 30 min |
| Sun 1 PM | Report Chapter 4 (results) | 2 hrs |
| Mon 9 AM | Final proofreading | 1 hr |

**Total**: ~14 hours actual work across 2 days, with buffer built in

---

## 🛠️ Troubleshooting

### **"ModuleNotFoundError: torch"**
```powershell
pip install torch torch-geometric scikit-learn
```

### **"pairs.csv not found"**
```powershell
# Check it exists:
ls pairs.csv
# If not, run:
python assemble_pairs.py
```

### **"AUROC is very low (< 0.50)"**
- This is **okay**! Document it honestly
- Check pairs.csv structure (should be binary labels 0/1)
- Cosine-only baseline is still valid fallback

### **Model training hangs**
- CPU training is slow but should finish in <5 min per epoch
- Press Ctrl+C to stop, try fewer epochs (EPOCHS=10 for testing)

### **final_model.pt too large (>10 MB)**
- Normal is 200-500 KB
- If larger, you may have incorrect in_channels dimension
- Check your graph creation in gat_model.py

---

## ✅ Submission (Monday)

**Your deliverables**:
1. ✅ final_model.pt (model file)
2. ✅ eval_metrics.json (AUROC + results)
3. ✅ Updated gat_model.py with final hyperparameters
4. ✅ Chapter 4 of report (Results table + ablation)
5. ✅ All code committed to GitHub

**Report Chapter 4 must include**:
- AUROC: [your value from eval_metrics.json]
- Baseline comparison: Cosine-only AUROC
- Sample predictions: Top 3-5 drugs for Parkinson's
- Note any limitations (e.g., small training set)

---

## 📞 If You Get Stuck

1. **Check this guide** — most issues are here
2. **Check gat_model.py** — comments explain each step
3. **Ask Person B** — they know the data pipeline
4. **Run with verbose mode**:
   ```powershell
   python gat_model.py 2>&1 | Tee-Object -FilePath debug.log
   # Check debug.log for errors
   ```

---

## 🎯 Remember

- **You don't need to rebuild anything** — the cosine-only pipeline already works
- **Your GAT is an enhancement, not a requirement** — if it fails, we document it and submit with cosine
- **Honest reporting beats hype** — "AUROC 0.65, document limitation" is better than fake numbers
- **Person B is waiting on pairs.csv** — make that your first priority

You've got this! 💪

