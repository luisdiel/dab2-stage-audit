# DAB2 Stage Scan Audit — Multi-User Web App

A collaborative web application for container stage auditing at DAB2. Replaces the local HTML tool with a shared, synchronized version accessible from any device via a web link.

## 🚀 Quick Start (Local Testing)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the app
streamlit run app.py

# 3. Open in browser
# → http://localhost:8501

```

The app will start with a **local JSON database** — perfect for testing. All data is stored in `audit_data.json`.

## 🌐 Deploy to Streamlit Cloud (FREE)

This is the recommended approach for your team — everyone accesses it via a URL, no installation needed.

### Step 1: Push to GitHub

```bash
git init
git add .
git commit -m "DAB2 Stage Audit Web App"
git remote add origin https://github.com/YOUR_USERNAME/dab2-stage-audit.git
git push -u origin main

```

### Step 2: Connect to Streamlit Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Sign in with GitHub
3. Click "New app"
4. Select your repo → Branch: `main` → Main file: `app.py`
5. Click "Deploy"

Your app will be live at: `https://your-app-name.streamlit.app`

### Step 3: Share the Link

Send the URL to your AAs — they open it in any browser, no install required!

## 🔄 Multi-User Sync with Supabase (Recommended for Production)

For real-time sync between multiple users, connect Supabase (free tier):

### Setup Supabase

1. Go to [supabase.com](https://supabase.com) → Create a free project
2. Run this SQL in the SQL Editor:

```sql
-- Audit records table
CREATE TABLE audits (
    id BIGSERIAL PRIMARY KEY,
    location TEXT NOT NULL,
    shift TEXT NOT NULL,
    audit_date TEXT NOT NULL,
    period TEXT DEFAULT '',
    status TEXT DEFAULT '',
    container TEXT DEFAULT '',
    mix_match BOOLEAN DEFAULT FALSE,
    pvm BOOLEAN DEFAULT FALSE,
    label_problem BOOLEAN DEFAULT FALSE,
    qr_issue BOOLEAN DEFAULT FALSE,
    auditor TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(location, shift, audit_date)
);

-- Area claims table (lock system)
CREATE TABLE area_claims (
    id BIGSERIAL PRIMARY KEY,
    area TEXT NOT NULL,
    shift TEXT NOT NULL,
    audit_date TEXT NOT NULL,
    auditor TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(area, shift, audit_date)
);

-- Indexes for fast queries
CREATE INDEX idx_audits_shift_date ON audits(shift, audit_date);
CREATE INDEX idx_claims_shift_date ON area_claims(shift, audit_date);

```

1. Get your project URL and anon key from: Settings → API
2. Add them as secrets in Streamlit Cloud:- Go to your app settings → Secrets

- Add:```toml SUPABASE_URL = "[https://your-project.supabase.co](https://your-project.supabase.co)" SUPABASE_KEY = "your-anon-key-here"

```

## 📱 Features

### Original Features (Preserved)

- ✅ Shift selection (FHD, FHN, BHD, BHN)
- ✅ Period tracking (P1, P2, P3)
- ✅ 410 STG locations across 5 areas
- ✅ Container scan + Trouble Tool link
- ✅ Flags: Mix Match, PVM, Label Problem, QR Issue
- ✅ Mark Empty / Confirm & Next workflow
- ✅ Next Un-audited jump
- ✅ Progress stats (overall, by area, by period)
- ✅ Recent scans log
- ✅ CSV export
- ✅ Dark theme UI

### New Multi-User Features

- 🆕 **User Login** — track who audited what
- 🆕 **Shared Database** — everyone sees same data
- 🆕 **Area Claim System** — prevents duplicate work
- 🆕 **Real-time Progress** — see team progress live
- 🆕 **No Installation** — just open a URL
- 🆕 **Works on any device** — laptop, tablet, phone

## 📁 Project Structure

```

dab2_stage_audit_app/ ├── app.py # Main Streamlit application ├── locations.py # All 410 STG locations + area mappings ├── database.py # Database layer (Local JSON or Supabase) ├── requirements.txt # Python dependencies ├── .streamlit/ │ └── config.toml # Theme & server config └── README.md # This file

```

## 🔧 Configuration

| Setting | Default | Description |
| --- | --- | --- |
| Database | Local JSON | Set `SUPABASE_URL` + `SUPABASE_KEY` for cloud DB |
| Theme | Dark blue | Matches original tool aesthetic |
| Claim timeout | 30 min | Area claims expire after 30 minutes of inactivity |

## 💡 Tips

- **QR Scanning**: The text input accepts typed values. For actual QR scanning on mobile, you can use the device camera with a companion QR scanner app that pastes to clipboard.
- **Area Claims**: Claims expire after 30 minutes. If someone leaves without releasing, it auto-frees.
- **Data Safety**: With Supabase, all data is backed up in the cloud. With local JSON, export CSV regularly.

## 🛣️ Future Enhancements

- [ ] QR code camera scanning (via Streamlit webcam)
- [ ] Push notifications when all areas complete
- [ ] Historical shift comparison dashboard
- [ ] Auto-assignment of areas based on auditor count
- [ ] Integration with QR map learning from original tool

```

