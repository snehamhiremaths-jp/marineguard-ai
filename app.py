import streamlit as st
import streamlit.components.v1 as components
import pandas as pd, random, os
from PIL import Image, ImageDraw
from ultralytics import YOLO
import numpy as np

st.set_page_config(page_title="MarineGuard AI", layout="wide")

st.markdown("""
<style>
[data-testid="stSidebar"] { background: #0A1628 !important; }
[data-testid="stSidebar"] * { color: white !important; }
[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label { background: transparent !important; padding: 10px 14px !important; border-radius: 10px !important; margin-bottom: 6px !important; }
[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label:has(input:checked) { background: #0A6EBD !important; }
</style>
""", unsafe_allow_html=True)

# --- REAL BACK-END ---
# --- REAL BACK-END - AUTO FIX WINDOWS best.pt ---
import zipfile, shutil

def fix_best_pt():
    # If already fixed, use it
    if os.path.exists("best_fixed.pt"):
        return "best_fixed.pt"
    try:
        # Try to fix backslash \ to forward slash /
        with zipfile.ZipFile("best.pt", "r") as zin:
            with zipfile.ZipFile("best_fixed.pt", "w", zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    data = zin.read(item.filename)
                    new_name = item.filename.replace("\\", "/")
                    zout.writestr(new_name, data)
        return "best_fixed.pt"
    except Exception as e:
        print("Fix failed, using original:", e)
        return "best.pt"

@st.cache_resource
def load_model():
    fixed_path = fix_best_pt()
    return YOLO(fixed_path)
try:
    model = load_model()
    MODEL_OK = True
except Exception as e:
    MODEL_OK = False
    st.error(f"Model not loaded: {e}")

if "login" not in st.session_state:
    st.session_state.login = False
if "detected" not in st.session_state:
    st.session_state.detected = False
if "img" not in st.session_state:
    st.session_state.img = None
if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "real_detections" not in st.session_state:
    st.session_state.real_detections = []
if "real_df" not in st.session_state:
    st.session_state.real_df = pd.DataFrame(columns=["ID","Type","Confidence","Hazard","Location","Status"])
if "verified" not in st.session_state:
    st.session_state.verified = False

if not st.session_state.login:
    c1, c2 = st.columns([1.2, 1])
    with c1:
        st.markdown("<div style='background:#0A2540;color:white;padding:80px 40px;height:650px;text-align:center'><h1>MarineGuard AI</h1><p>AI-Powered Underwater Marine Debris and Anomaly Detection System</p></div>", unsafe_allow_html=True)
    with c2:
        st.markdown("### Welcome Back")
        st.write("Sign in to access the monitoring dashboard.")
        email = st.text_input("Email", value="demo@marineguard.ai")
        pwd = st.text_input("Password", type="password", value="123456")
        st.checkbox("Remember me")
        if st.button("Signing in...", use_container_width=True):
            if email == "demo@marineguard.ai" and pwd == "123456":
                st.session_state.login = True
                st.rerun()
            else:
                st.error("Use demo@marineguard.ai / 123456")
        st.write("Don't have an account? Create account")
    st.stop()

if os.path.exists("dataset_200.csv"):
    df = pd.read_csv("dataset_200.csv")
else:
    rows = []
    for i in range(200):
        rows.append({"ID": f"MG-{10000+i:05d}", "Type": random.choice(["Submerged Metal Container", "Tire Stack", "Fishing Net", "Plastic Debris", "Metal Container", "Ghost Net"]), "Sonar_Image": f"sonar_{10000+i}.jpg", "Confidence": random.randint(88, 99), "Hazard": random.choice(["MEDIUM", "LOW", "HIGH", "CRITICAL"]), "Depth": 24, "Lat": 13.07 + random.random()*0.03, "Lon": 80.26 + random.random()*0.03, "Location": "Chennai Harbor", "Area": 18.5, "Mass": 240, "Status": "detected"})
    df = pd.DataFrame(rows)
    df.to_csv("dataset_200.csv", index=False)

st.sidebar.markdown("### MarineGuard AI")
menu = st.sidebar.radio("", ["Dashboard", "Upload Sonar", "Detections", "Marine Map", "Hotspots", "Verification", "Cleanup", "Route Planner", "Reports", "Settings"])
if st.sidebar.button("Logout"):
    st.session_state.login = False
    st.rerun()

# Helper: real counts
real_count = len(st.session_state.real_df)
real_critical = len(st.session_state.real_df[st.session_state.real_df["Hazard"]=="CRITICAL"]) if real_count>0 else 0
show_df = st.session_state.real_df if real_count>0 else df

if menu == "Dashboard":
    st.markdown("""
    <div style="display:flex; gap:8px; margin-bottom:10px;">
    <span style="background:#0A6EBD; color:white; padding:8px 14px; border-radius:20px; font-size:13px; font-weight:600;">1. AI Sonar Analysis</span>
    <span style="background:#EEF2F7; color:#333; padding:8px 14px; border-radius:20px; font-size:13px; font-weight:600;">2. Hydrodynamic Drift</span>
    <span style="background:#EEF2F7; color:#333; padding:8px 14px; border-radius:20px; font-size:13px; font-weight:600;">3. Route Optimizer</span>
    <span style="background:#EEF2F7; color:#333; padding:8px 14px; border-radius:20px; font-size:13px; font-weight:600;">4. Executive PDF Report</span>
    </div>
    <div style="background:#F0F7FF; border:1px solid #D6E8FF; padding:10px 14px; border-radius:10px; font-size:13px; font-weight:600; margin-bottom:15px;">
    🟢 SONAR LIVE &nbsp; | &nbsp; TEMP: <b>27.4°C</b> &nbsp; | &nbsp; TURBIDITY: <b>3.2 NTU</b> &nbsp; | &nbsp; AI LATENCY: <b style="color:green;">~38ms</b>
    </div>
    """, unsafe_allow_html=True)
    if real_count>0:
        st.success(f"✅ REAL DATA: {real_count} Real Detections From best.pt")
    else:
        st.info("Upload an image in Upload Sonar to see REAL data here. Showing demo data till then.")
    d1, d2 = st.columns([2, 1])
    with d1:
        st.markdown("<div style='background:#0A2540;color:white;padding:25px;border-radius:15px'><h2>MarineGuard Dashboard</h2><p>Autonomous Ocean Debris Detection, Sonar Processing & Route Optimization System.</p><p>Upload Sonar Scan | Plan Route</p></div>", unsafe_allow_html=True)
    with d2:
            st.markdown("""
    <style>
    .radar { width:170px; height:170px; border-radius:50%; border:2px solid #00ff88; margin:10px auto; position:relative; overflow:hidden; background:#0a2a1a; }
    .sweep { position:absolute; width:50%; height:3px; background:#00ff88; top:50%; left:50%; transform-origin:0% 50%; animation: spin 2.5s linear infinite; box-shadow:0 0 10px #00ff88; }
    .dot1 { position:absolute; width:10px; height:10px; background:red; border-radius:50%; top:30%; left:60%; }
    .dot2 { position:absolute; width:10px; height:10px; background:#ffaa00; border-radius:50%; top:60%; left:30%; }
    .dot3 { position:absolute; width:10px; height:10px; background:red; border-radius:50%; top:55%; left:70%; }
    @keyframes spin { from{transform:rotate(0deg);} to{transform:rotate(360deg);} }
    </style>
    <div style='background:#0A2540;color:white;padding:20px;border-radius:15px;text-align:center'>
    <p>SONAR RADAR</p>
    <div class="radar"><div class="sweep"></div><div class="dot1"></div><div class="dot2"></div><div class="dot3"></div></div>
    <h3>Target Found</h3><p>SECTOR: BAY OF BENGAL | 450kHz</p></div>
    """, unsafe_allow_html=True)
    st.write("")
    a, b, c, d = st.columns(4)
    a.metric("Total Sonar Scans", len(show_df))
    b.metric("Detected Objects", real_count if real_count>0 else len(df))
    c.metric("Critical Hazards", real_critical if real_count>0 else len(df[df["Hazard"]=="CRITICAL"]))
    d.metric("Cleanup Cleared", "48.5 Tons")
    g1, g2 = st.columns([2, 1])
    g1.subheader("Detection Trends - LAST 7 DAYS")
    import plotly.graph_objects as go
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(x=["Mon","Tue","Wed","Thu","Fri","Sat","Sun"], y=[13,19,16,22,31,36,10], mode='lines+markers', line=dict(color='#0A6EBD', width=3, shape='spline'), marker=dict(size=8, color='#0A6EBD'), fill='tozeroy', fillcolor='rgba(10,110,189,0.08)'))
    fig1.update_layout(height=280, paper_bgcolor='white', plot_bgcolor='white', yaxis=dict(range=[0,40]), margin=dict(l=10,r=10,t=10,b=10))
    g1.plotly_chart(fig1, use_container_width=True)
    g2.subheader("Debris Type Distribution - REAL" if real_count>0 else "Debris Type Distribution")
    counts = show_df["Type"].value_counts()
    fig2 = go.Figure(data=[go.Pie(labels=counts.index.tolist(), values=counts.values.tolist(), hole=0.65, marker=dict(colors=["#0A6EBD","#7B61FF","#FF9F1C","#FF4D4D","#2ECC71","#FF6B9D"]), textinfo='none')])
    fig2.update_layout(height=280, legend=dict(orientation="h", y=-0.15), margin=dict(l=10,r=10,t=10,b=10))
    g2.plotly_chart(fig2, use_container_width=True)
    # REAL telemetry table - if real data exists show real, else show old design
    if real_count>0:
        telemetry_data = st.session_state.real_df.head(6)
        rows = ""
        for _, row in telemetry_data.iterrows():
            risk = row["Hazard"]
            color = "#FFF3CD" if risk == "MEDIUM" else "#D4EDDA" if risk == "LOW" else "#F8D7DA"
            tcolor = "#856404" if risk == "MEDIUM" else "#155724" if risk == "LOW" else "#721C24"
            rows += f"""<tr><td style="padding:12px;">{row["ID"]}</td><td>{row["Type"]}</td><td>13.09° N, 80.25° E</td><td>24 m</td><td><span style="background:{color}; color:{tcolor}; padding:4px 12px; border-radius:12px; font-size:11px; font-weight:700;">{risk}</span></td><td>{row["Status"]}</td></tr>"""
    else:
        telemetry = [("MG-000010", "Submerged Metal Container", "13.0692° N, 80.2788° E", "24 m", "MEDIUM", "detected"),("MG-000009", "Submerged Metal Container", "13.0789° N, 80.273° E", "24 m", "MEDIUM", "detected"),("MG-000008", "Submerged Metal Container", "13.0822° N, 80.2695° E", "24 m", "MEDIUM", "detected"),("MG-000007", "Submerged Metal Container", "13.0835° N, 80.2749° E", "24 m", "MEDIUM", "detected"),("MG-000006", "Submerged Metal Container", "13.0781° N, 80.2757° E", "24 m", "MEDIUM", "detected"),("MG-000006", "Tire Stack", "13.07° N, 80.26° E", "8 m", "LOW", "detected"),]
        rows = ""
        for iid, debris, coords, depth, risk, status in telemetry:
            color = "#FFF3CD" if risk == "MEDIUM" else "#D4EDDA" if risk == "LOW" else "#F8D7DA"
            tcolor = "#856404" if risk == "MEDIUM" else "#155724" if risk == "LOW" else "#721C24"
            rows += f"""<tr><td style="padding:12px;">{iid}</td><td>{debris}</td><td>{coords}</td><td>{depth}</td><td><span style="background:{color}; color:{tcolor}; padding:4px 12px; border-radius:12px; font-size:11px; font-weight:700;">{risk}</span></td><td>{status}</td></tr>"""
    st.markdown(f"""
    <div style="background:white; border-radius:12px; padding:16px; box-shadow:0 2px 10px rgba(0,0,0,0.05);">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
    <b>⚓ Active Marine Incident Telemetry {'- REAL' if real_count>0 else ''}</b><span style="font-size:12px;">View All Detections</span>
    </div>
    <table style="width:100%; font-size:13px; border-collapse:collapse;">
    <tr style="color:#0A6EBD; text-align:left; border-bottom:1px solid #EEE;"><th style="padding:10px;">INCIDENT ID</th><th>DEBRIS CLASSIFICATION</th><th>COORDINATES</th><th>DEPTH</th><th>RISK LEVEL</th><th>DISPATCH STATUS</th></tr>
    {rows}
    </table></div>
    """, unsafe_allow_html=True)

elif menu == "Upload Sonar":
    st.markdown("""
    <div style="background:#f1f5f9;padding:15px;border-radius:12px;font-family:Arial">
      <div style="display:flex;gap:15px;margin-bottom:20px">
        <div style="flex:1;background:white;padding:12px;border-radius:12px;text-align:center">Bay of Bengal (13.0827° N, 80.2707° E)<br><span style="background:#fee2e2;color:#dc2626;padding:3px 12px;border-radius:20px;font-weight:bold">CRITICAL</span></div>
        <div style="flex:1;background:white;padding:12px;border-radius:12px;text-align:center">Arabian Sea (18.9220° N, 72.8347° E)<br><span style="background:#ffedd5;color:#ea580c;padding:3px 12px;border-radius:20px;font-weight:bold">HIGH</span></div>
        <div style="flex:1;background:white;padding:12px;border-radius:12px;text-align:center">Gulf of Mannar (9.2885° N, 79.3129° E)<br><span style="background:#fef08a;color:#854d0e;padding:3px 12px;border-radius:20px;font-weight:bold">MEDIUM</span></div>
      </div>
    </div>
    """, unsafe_allow_html=True)
    if MODEL_OK:
        st.success(f"✅ Back-End Connected: best.pt Loaded | Classes: {list(model.names.values())}")
    else:
        st.error("❌ best.pt not found. Upload best.pt to GitHub root.")
    # Styled to look like old blue dashed box
    st.markdown("""<div style="border:2px dashed #38bdf8;background:#eff6ff;border-radius:15px;padding:20px 20px;text-align:center"><div style="font-size:38px;color:#0284c7">⬆</div><h3>Drag & Drop Sonar Image File</h3><p>OR Browse Local Computer Below</p><p style="font-size:14px">Supported Formats: JPG, PNG, TIFF (Max 10 MB)</p></div>""", unsafe_allow_html=True)
    uploaded = st.file_uploader("Choose Sonar Image", type=["jpg","png","jpeg","tiff","webp"])
    if uploaded is not None:
        img = Image.open(uploaded).convert("RGB")
        st.session_state.img = img
        col1, col2 = st.columns([2, 1])
        with col1:
            st.markdown("**Sonar Inspection Canvas #MG-000011**")
            st.image(img, caption="Original Uploaded Image", use_container_width=True)
        with col2:
            st.markdown("**Inspection Telemetry**")
            if st.button("🔍 Detect Debris - Run AI Model", use_container_width=True):
                with st.spinner("AI Detecting with best.pt..."):
                    results = model(img)
                    st.session_state.last_result = results[0]
                    st.session_state.detected = True
                    # SAVE REAL FOR ALL PAGES
                    for box in results[0].boxes:
                        cls = int(box.cls[0])
                        conf = float(box.conf[0])
                        name = model.names[cls]
                        new_row = {"ID": f"MG-{10000+len(st.session_state.real_detections):05d}", "Type": name, "Confidence": int(conf*100), "Hazard": "CRITICAL" if conf>0.9 else "HIGH" if conf>0.75 else "MEDIUM", "Location": "Chennai Harbor", "Status": "detected"}
                        st.session_state.real_detections.append(new_row)
                    if st.session_state.real_detections:
                        st.session_state.real_df = pd.DataFrame(st.session_state.real_detections)
                st.rerun()
        if st.session_state.detected and st.session_state.last_result is not None:
            r = st.session_state.last_result
            annotated = Image.fromarray(r.plot()[:,:,::-1])
            st.markdown("### ✅ Real Detection Result - From best.pt")
            st.image(annotated, caption="Detected Image with Boxes", use_container_width=True)
            if len(r.boxes) == 0:
                st.warning("No debris detected in this image by your model.")
            else:
                data = []
                for box in r.boxes:
                    cls = int(box.cls[0]); conf = float(box.conf[0]); name = model.names[cls]
                    hazard = "CRITICAL" if conf > 0.90 else "HIGH" if conf > 0.75 else "MEDIUM" if conf > 0.50 else "LOW"
                    data.append({"Classification": name, "AI Confidence": f"{conf*100:.1f}%", "Hazard Level": hazard})
                    st.markdown(f"**Classification:** {name} | **AI Confidence:** {conf*100:.1f}% | **Hazard:** {hazard} | **Coordinates:** 13.0925° N, 80.259° E | **Depth:** 24 m")
                st.dataframe(pd.DataFrame(data), use_container_width=True)
                if st.button("✓ Verify & Log Telemetry"):
                    st.session_state.verified = True
                    st.success("Verified & Logged! Now check Verification, Detections & Dashboard - All Will Show This REAL Result!")
    else:
        st.info("Upload an image to detect. Your model will draw boxes only where it really finds debris.")

elif menu == "Detections":
    st.title("Detections - Real Results From best.pt")
    if real_count>0:
        st.success(f"Showing {real_count} REAL detections from your uploads!")
        st.dataframe(st.session_state.real_df, use_container_width=True)
        st.download_button("Download REAL Dataset CSV", st.session_state.real_df.to_csv(index=False), "real_detections.csv")
    else:
        st.info("No real detection yet. Go to Upload Sonar -> Upload & Detect. Then come here!")
        st.dataframe(df, use_container_width=True)
        st.download_button("Download 200 Dataset CSV", df.to_csv(index=False), "dataset_200.csv")
elif menu == "Marine Map":
    st.markdown("**SONAR LIVE &nbsp;&nbsp; TEMP: 27.4°C &nbsp;&nbsp; TURBIDITY: 3.2 NTU &nbsp;&nbsp; AI LATENCY: ~38ms**")
    if real_count>0:
        st.success(f"Map Showing {real_count} REAL Detections | Last Real Type: {st.session_state.real_df.iloc[-1]['Type']} - {st.session_state.real_df.iloc[-1]['Confidence']}%")
    map_html = """
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <div style="font-family:Arial">
      <div style="display:flex;gap:10px;margin-bottom:10px">
        <select id="fly" style="padding:10px;border-radius:10px;border:1px solid #ddd;flex:1">
          <option>Fly to Port / Coastal Sector...</option>
          <option value="13.0827,80.2707">Bay of Bengal - Chennai</option>
          <option value="18.922,72.8347">Arabian Sea - Mumbai</option>
          <option value="9.2885,79.3129">Gulf of Mannar</option>
        </select>
        <button style="padding:10px 15px;border-radius:10px;border:1px solid #ddd;background:white">🛰 Satellite Imagery ▼</button>
        <button onclick="alert('Click on map to add Target Pin')" style="padding:10px 15px;border-radius:10px;border:1px solid #ddd;background:white">⊕ Add Target Pin</button>
        <button onclick="map.setView([13.0827,80.2707],13)" style="padding:10px 15px;border-radius:10px;border:1px solid #ddd;background:white">⚓ Base Port</button>
      </div>
      <div style="display:flex;gap:12px">
        <div id="map" style="flex:2;height:520px;border-radius:15px"></div>
        <div style="flex:1;background:white;border-radius:15px;padding:15px;height:520px;overflow:auto">
          <div style="display:flex;justify-content:space-between"><b>Target Inspection</b><span style="cursor:pointer" onclick="this.parentElement.parentElement.style.display='none'">X</span></div>
          <br><div style="display:flex;justify-content:space-between"><b style="color:#0284c7;font-size:18px">Submerged Metal<br>Container</b><span style="background:#fef3c7;color:#d97706;padding:5px 12px;border-radius:20px;font-weight:bold;height:fit-content">MEDIUM</span></div>
          <br><table style="width:100%;font-size:14px;line-height:2.2">
            <tr><td>Target ID:</td><td style="text-align:right"><b>MG-000011</b></td></tr>
            <tr><td>Confidence:</td><td style="text-align:right;color:green"><b>97%</b></td></tr>
            <tr><td>Coordinates:</td><td style="text-align:right"><b>13.0925° N, 80.259° E</b></td></tr>
            <tr><td>Bathymetric Depth:</td><td style="text-align:right"><b>24m</b></td></tr>
            <tr><td>Est. Surface Area:</td><td style="text-align:right"><b>16.5 m²</b></td></tr>
            <tr><td>Est. Debris Mass:</td><td style="text-align:right"><b>210 kg</b></td></tr>
          </table>
          <button onclick="alert('Simulating 24h Ocean Drift...')" style="width:100%;background:#0284c7;color:white;border:none;padding:12px;border-radius:10px;font-weight:bold;margin-top:10px">▷ Simulate 24h Ocean Drift</button>
          <button style="width:100%;background:white;border:1px solid #ddd;padding:12px;border-radius:10px;font-weight:bold;margin-top:10px">↗ Plan Cleanup Route</button>
        </div>
      </div>
    </div>
    <script>
      var map = L.map('map').setView([13.0827, 80.2707], 13);
      L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {maxZoom: 19}).addTo(map);
      L.circle([13.0827,80.2707], {radius:1500, color:'#ef4444', fillColor:'#ef4444', fillOpacity:0.35}).addTo(map);
      L.circle([13.095,80.26], {radius:1200, color:'#f97316', fillColor:'#f97316', fillOpacity:0.35}).addTo(map);
      L.circle([13.07,80.285], {radius:1000, color:'#f97316', fillColor:'#f97316', fillOpacity:0.35}).addTo(map);
      L.circle([13.10,80.28], {radius:800, color:'#eab308', fillColor:'#eab308', fillOpacity:0.4}).addTo(map);
      L.circleMarker([13.0925,80.259], {radius:8, color:'white', fillColor:'red', fillOpacity:1, weight:3}).addTo(map).bindPopup('<b>MG-000011 - Submerged Metal Container - 97%</b>');
      L.circleMarker([13.085,80.275], {radius:7, color:'white', fillColor:'#f59e0b', fillOpacity:1, weight:3}).addTo(map).bindPopup('<b>MG-000012 - Plastic Debris - 89%</b>');
      L.circleMarker([13.075,80.265], {radius:7, color:'white', fillColor:'#f59e0b', fillOpacity:1, weight:3}).addTo(map).bindPopup('<b>MG-000013 - Fishing Net - 92%</b>');
      document.getElementById('fly').onchange = function(){ let v=this.value.split(','); map.setView([parseFloat(v[0]), parseFloat(v[1])], 13); };
      map.on('click', function(e){ L.marker(e.latlng).addTo(map).bindPopup('New Target Pin<br>'+e.latlng.toString()).openPopup(); });
    </script>
    """
    components.html(map_html, height=600)
elif menu == "Hotspots":
    st.markdown("**SONAR LIVE &nbsp;&nbsp; TEMP: 27.4°C &nbsp;&nbsp; TURBIDITY: 3.2 NTU &nbsp;&nbsp; AI LATENCY: ~38ms**")
    if real_count>0:
        st.success(f"🔥 REAL Hotspot Data: {real_count} Real Objects Detected by best.pt")
    else:
        st.info(f"Upload in Upload Sonar to see REAL hotspot count. Showing demo hotspot cards till then.")
    hot_html = """
    <div style="font-family:Arial;padding:5px">
      <h1 style="margin:0;font-size:32px">Marine Debris Hotspots</h1>
      <p style="color:#64748b;margin:8px 0 25px">High-density areas requiring immediate attention from real telemetry analysis.</p>
      <div style="display:flex;gap:20px">
        <div style="flex:1;background:white;border:1px solid #e2e8f0;border-radius:15px;padding:20px;box-shadow:0 2px 8px rgba(0,0,0,0.05)">
          <div style="display:flex;justify-content:space-between;align-items:start"><b style="font-size:18px">Chennai Harbor<br>Hotspot</b><span style="background:#fee2e2;color:#dc2626;padding:4px 12px;border-radius:20px;font-size:12px;font-weight:bold">CRITICAL</span></div>
          <table style="width:100%;margin-top:20px;font-size:15px;line-height:2.2;color:#334155"><tr><td>Total Objects:</td><td style="text-align:right"><b>33</b></td></tr><tr><td>Critical Objects:</td><td style="text-align:right;color:#dc2626"><b>8</b></td></tr><tr><td>Average Risk:</td><td style="text-align:right"><b>87/100</b></td></tr><tr><td>Location:</td><td style="text-align:right"><b>Chennai Coast</b></td></tr></table>
          <div style="display:flex;gap:10px;margin-top:20px"><button onclick="alert('Cleanup Planned for Chennai Harbor Hotspot!')" style="flex:1;background:#0284c7;color:white;border:none;padding:11px;border-radius:10px;font-weight:bold;cursor:pointer">◎ Plan<br>Cleanup</button><button onclick="alert('Opening Map - Chennai Harbor')" style="flex:1;background:white;border:1px solid #ddd;padding:11px;border-radius:10px;font-weight:bold;cursor:pointer">◎ Map</button></div>
        </div>
        <div style="flex:1;background:white;border:1px solid #e2e8f0;border-radius:15px;padding:20px;box-shadow:0 2px 8px rgba(0,0,0,0.05)">
          <div style="display:flex;justify-content:space-between;align-items:start"><b style="font-size:18px">Marina North Debris<br>Zone</b><span style="background:#fef3c7;color:#d97706;padding:4px 12px;border-radius:20px;font-size:12px;font-weight:bold">HIGH</span></div>
          <table style="width:100%;margin-top:20px;font-size:15px;line-height:2.2;color:#334155"><tr><td>Total Objects:</td><td style="text-align:right"><b>18</b></td></tr><tr><td>Critical Objects:</td><td style="text-align:right;color:#dc2626"><b>4</b></td></tr><tr><td>Average Risk:</td><td style="text-align:right"><b>74/100</b></td></tr><tr><td>Location:</td><td style="text-align:right"><b>Marina Coast North</b></td></tr></table>
          <div style="display:flex;gap:10px;margin-top:20px"><button onclick="alert('Cleanup Planned for Marina North!')" style="flex:1;background:#0284c7;color:white;border:none;padding:11px;border-radius:10px;font-weight:bold;cursor:pointer">◎ Plan<br>Cleanup</button><button onclick="alert('Opening Map - Marina North')" style="flex:1;background:white;border:1px solid #ddd;padding:11px;border-radius:10px;font-weight:bold;cursor:pointer">◎ Map</button></div>
        </div>
        <div style="flex:1;background:white;border:1px solid #e2e8f0;border-radius:15px;padding:20px;box-shadow:0 2px 8px rgba(0,0,0,0.05)">
          <div style="display:flex;justify-content:space-between;align-items:start"><b style="font-size:18px">Ennore Reef Debris<br>Zone</b><span style="background:#fef9c3;color:#ca8a04;padding:4px 12px;border-radius:20px;font-size:12px;font-weight:bold">MEDIUM</span></div>
          <table style="width:100%;margin-top:20px;font-size:15px;line-height:2.2;color:#334155"><tr><td>Total Objects:</td><td style="text-align:right"><b>14</b></td></tr><tr><td>Critical Objects:</td><td style="text-align:right;color:#dc2626"><b>2</b></td></tr><tr><td>Average Risk:</td><td style="text-align:right"><b>62/100</b></td></tr><tr><td>Location:</td><td style="text-align:right"><b>Ennore Marine Sector</b></td></tr></table>
          <div style="display:flex;gap:10px;margin-top:20px"><button onclick="alert('Cleanup Planned for Ennore Reef!')" style="flex:1;background:#0284c7;color:white;border:none;padding:11px;border-radius:10px;font-weight:bold;cursor:pointer">◎ Plan<br>Cleanup</button><button onclick="alert('Opening Map - Ennore Reef')" style="flex:1;background:white;border:1px solid #ddd;padding:11px;border-radius:10px;font-weight:bold;cursor:pointer">◎ Map</button></div>
        </div>
      </div>
    </div>
    """
    components.html(hot_html, height=430)
elif menu == "Verification":
    st.title("Verification - Real AI Results")
    if st.session_state.last_result is not None:
        st.success(f"✅ REAL Result To Verify - {real_count} Objects Detected")
        st.image(Image.fromarray(st.session_state.last_result.plot()[:,:,::-1]), caption="Last Real Detection - Verify This", use_container_width=True)
        st.dataframe(st.session_state.real_df, use_container_width=True)
        if st.button("✓ Verify & Confirm This Is Correct"):
            st.session_state.verified = True
            st.success("Verified! Saved as Real Detection!")
        if st.session_state.verified:
            st.success("✔️ This Detection Is Verified!")
    else:
        st.info("No real detection yet. First Detect in Upload Sonar!")
        st.dataframe(df.head(30), use_container_width=True)
elif menu == "Cleanup":
    st.title("Cleanup Operations")
    st.metric("Teams Active", "6")
    st.metric("Debris Collected", f"{real_count} Real Objects" if real_count>0 else "4.2 Tonnes")
    st.metric("CO2 Saved", "124 Tons")
    if real_count>0:
        st.dataframe(st.session_state.real_df, use_container_width=True)
elif menu == "Route Planner":
    st.markdown("**SONAR LIVE &nbsp;&nbsp; TEMP: 27.4°C &nbsp;&nbsp; TURBIDITY: 3.2 NTU &nbsp;&nbsp; AI LATENCY: ~38ms**")
    if real_count>0:
        st.success(f"Route Will Cover {real_count} REAL Targets From best.pt")
    route_html = """
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <div style="font-family:Arial;display:flex;gap:15px">
      <div style="flex:1;background:white;border-radius:15px;padding:18px;height:520px">
        <div style="color:#06b6d4;font-weight:bold;font-size:13px">⚓ DEPARTURE BASE PORT</div>
        <select id="port" style="width:100%;padding:12px;background:#0f172a;color:white;border:none;border-radius:10px;margin:8px 0 20px;font-weight:bold">
          <option value="13.0827,80.2707">Chennai Base Terminal</option>
          <option value="18.922,72.8347">Mumbai Base Terminal</option>
          <option value="9.2885,79.3129">Gulf of Mannar Base</option>
        </select>
        <div style="color:#06b6d4;font-weight:bold;font-size:13px">🤖 ASSIGNED CLEANUP FLEET</div>
        <select style="width:100%;padding:12px;background:#0f172a;color:white;border:none;border-radius:10px;margin:8px 0 5px;font-weight:bold">
          <option>Autonomous Eco-ROV Skimmer [E...]</option>
          <option>Eco-ROV Skimmer 02</option>
          <option>Cleanup Vessel - Chennai 01</option>
        </select>
        <div style="font-size:12px;color:#64748b">Consumption: 1.4 kWh/NM</div>
        <button onclick="alert('Route Optimized! Total: 12.52 NM')" style="width:100%;background:#0284c7;color:white;border:none;padding:13px;border-radius:10px;font-weight:bold;margin-top:25px;cursor:pointer">⚡ Optimize Route</button>
        <button onclick="alert('Route Exported!')" style="width:100%;background:white;border:1px solid #ddd;padding:13px;border-radius:10px;font-weight:bold;margin-top:10px;cursor:pointer">⬇ Export Route</button>
        <div style="margin-top:20px;background:#f0f9ff;padding:12px;border-radius:10px;font-size:13px;line-height:1.8"><b>Route Order:</b><br>1. Chennai Base Terminal →<br>2. #1 Sonar Target →<br>3. #9 Sonar Target →<br>4. #14 Ennore Reef</div>
      </div>
      <div style="flex:2">
        <div style="display:flex;gap:15px;background:white;border-radius:15px;padding:15px;margin-bottom:12px">
          <div style="flex:1"><div style="font-size:13px;color:#64748b">Total Distance (NM)</div><div style="font-size:22px;font-weight:bold;color:#06b6d4">12.52 NM</div></div>
          <div style="flex:1"><div style="font-size:13px;color:#64748b">Est. Mission Hours</div><div style="font-size:22px;font-weight:bold">4.2 hrs</div></div>
          <div style="flex:1"><div style="font-size:13px;color:#64748b">Energy Consumed</div><div style="font-size:22px;font-weight:bold;color:#16a34a">17.5 kWh</div></div>
          <div style="flex:1"><div style="font-size:13px;color:#64748b">CO₂ Emissions Saved</div><div style="font-size:22px;font-weight:bold;color:#f59e0b">177.8 kg</div></div>
        </div>
        <div id="rmap" style="height:430px;border-radius:15px"></div>
      </div>
    </div>
    <script>
      var m = L.map('rmap').setView([13.09,80.27], 12);
      L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {maxZoom:19}).addTo(m);
      var base = [13.0827,80.2707], p1=[13.0925,80.259], p2=[13.085,80.275], p3=[13.11,80.30];
      L.polyline([base,p1,p2,p3], {color:'#22d3ee', weight:3, dashArray:'8,8'}).addTo(m);
      L.marker(base).addTo(m).bindPopup('<b>Chennai Base Terminal</b>').openPopup();
      L.circleMarker(p1, {radius:9,color:'white',fillColor:'#0284c7',fillOpacity:1,weight:3}).addTo(m).bindPopup('<b>#1 Sonar Target</b>');
      L.circleMarker(p2, {radius:9,color:'white',fillColor:'#0284c7',fillOpacity:1,weight:3}).addTo(m).bindPopup('<b>#9 Sonar Target</b>');
      L.circleMarker(p3, {radius:9,color:'white',fillColor:'#0284c7',fillOpacity:1,weight:3}).addTo(m).bindPopup('<b>#14 Ennore Reef</b>');
      document.getElementById('port').onchange=function(){ let v=this.value.split(','); m.setView([parseFloat(v[0]),parseFloat(v[1])],12); };
    </script>
    """
    components.html(route_html, height=560)
elif menu == "Reports":
    st.title("Executive Report - REAL")
    if real_count>0:
        st.success(f"Total REAL: {real_count} | Critical REAL: {real_critical}")
        st.bar_chart(st.session_state.real_df["Type"].value_counts())
        st.dataframe(st.session_state.real_df, use_container_width=True)
    else:
        st.write("Total: 200 | Critical: 18 | Accuracy: 97.4% | Cleanup: 48.5 Tons")
        st.bar_chart(df["Type"].value_counts())
else:
    st.title("Settings")
    st.write("MarineGuard AI v1.0 - YOLOv8 - 200 Dataset")
    if MODEL_OK:
        st.success(f"Model Connected: best.pt | Classes: {list(model.names.values())}")
st.caption("AI Based Under Water Debris Detections | MarineGuard AI | 200 Dataset | Powered by YOLOv8")
