
import streamlit as st
import pandas as pd, json, os
from datetime import datetime, time

BASE = os.path.dirname(__file__)
DATA_CSV = os.path.join(BASE,"data.csv")
DEVICES_JSON = os.path.join(BASE,"devices.json")
SCHED_JSON = os.path.join(BASE,"schedulers.json")

# --- Styles ---
st.set_page_config(layout="wide", page_title="BEMS Demo — Polished")
st.markdown("""
<style>
/* Card */
.card {
  background: linear-gradient(180deg, #ffffff, #f7f9fc);
  border-radius: 12px;
  padding: 14px;
  box-shadow: 0 6px 18px rgba(15, 23, 42, 0.08);
  margin-bottom: 12px;
}
.room-tile {
  border-radius: 10px;
  padding: 10px;
}
.status-badge {
  display:inline-block;
  padding:6px 10px;
  border-radius:999px;
  font-weight:600;
  color: white;
  font-size:0.9em;
}
.status-on { background: linear-gradient(90deg,#16a34a,#22c55e); }
.status-off { background: linear-gradient(90deg,#ef4444,#f97316); }
.device-row { padding:8px 0; border-bottom:1px solid #eee; }
.small-muted { color:#6b7280; font-size:0.9em; }
.kpi { font-size:1.4em; font-weight:700; }
</style>
""", unsafe_allow_html=True)

# --- Helpers ---
@st.cache_data
def load_data():
    df = pd.read_csv(DATA_CSV, parse_dates=['timestamp'])
    return df

def load_devices():
    if os.path.exists(DEVICES_JSON):
        with open(DEVICES_JSON,'r') as f:
            return json.load(f)
    return []

def save_devices(d):
    with open(DEVICES_JSON,'w') as f:
        json.dump(d,f,indent=2)

def load_sched():
    if os.path.exists(SCHED_JSON):
        with open(SCHED_JSON,'r') as f:
            return json.load(f)
    return []

def save_sched(s):
    with open(SCHED_JSON,'w') as f:
        json.dump(s,f,indent=2)

df = load_data()
floors = sorted({r.split('-')[0] for r in df['room'].unique()})
rooms_by_floor = {f: sorted([r for r in df['room'].unique() if r.startswith(f)]) for f in floors}

# --- Sidebar ---
st.sidebar.title("Navigation")
page = st.sidebar.radio("", ["Dashboard","Rooms","Devices","Scheduler","Control"])

# --- Dashboard ---
if page == "Dashboard":
    st.title("🏢 Building Energy Management — Dashboard")
    # Top KPIs
    total_power = df.groupby('timestamp')['power_w'].sum().iloc[-1]
    col1,col2,col3 = st.columns(3)
    col1.markdown(f"<div class='card'><div class='small-muted'>Total Building Power</div><div class='kpi'>{total_power:.0f} W</div></div>", unsafe_allow_html=True)
    # Floor cards
    cols = st.columns(len(floors))
    for i,floor in enumerate(floors):
        with cols[i]:
            room_list = rooms_by_floor[floor]
            agg = df[df['room'].isin(room_list)].groupby('timestamp')['power_w'].sum()
            latest = agg.iloc[-1]
            st.markdown(f"<div class='card'><h4>Floor: {floor}</h4><div class='small-muted'>Rooms: {len(room_list)}</div><div style='margin-top:8px'><b>{latest:.0f} W</b></div></div>", unsafe_allow_html=True)
    st.markdown("### Rooms Overview")
    # Room tiles with color and icon
    for floor in floors:
        st.markdown(f"#### {floor}")
        rcols = st.columns(2)
        idx=0
        for room in rooms_by_floor[floor]:
            room_df = df[df['room']==room].sort_values('timestamp')
            latest = room_df.iloc[-1]
            # device status quick
            devices = load_devices()
            devs = [d for d in devices if d['room']==room]
            status = "OFF"
            if any(d.get('status')=="ON" for d in devs):
                status = "ON"
            badge = "<span class='status-badge status-on'>ON</span>" if status=="ON" else "<span class='status-badge status-off'>OFF</span>"
            html = f"""
            <div class='room-tile card'>
              <div style='display:flex;justify-content:space-between;align-items:center'>
                <div>
                  <div style='font-weight:700'>{room}</div>
                  <div class='small-muted'>Power: {latest['power_w']:.0f} W • Current: {latest['current_a']:.2f} A</div>
                </div>
                <div style='text-align:right'>{badge}<div class='small-muted' style='margin-top:6px'>Devices: {len(devs)}</div></div>
              </div>
            </div>
            """
            with rcols[idx%2]:
                st.markdown(html, unsafe_allow_html=True)
            idx+=1

# --- Room page ---
elif page == "Rooms":
    st.title("📍 Rooms — Detailed View")
    floor = st.selectbox("Select floor", floors)
    room = st.selectbox("Select room", rooms_by_floor[floor])
    room_df = df[df['room']==room].sort_values('timestamp')
    latest = room_df.iloc[-1]
    c1,c2,c3 = st.columns([2,1,1])
    c1.markdown(f"<div class='card'><div class='small-muted'>Latest Power</div><div class='kpi'>{latest['power_w']:.2f} W</div></div>", unsafe_allow_html=True)
    c2.markdown(f"<div class='card'><div class='small-muted'>Current</div><div class='kpi'>{latest['current_a']:.2f} A</div></div>", unsafe_allow_html=True)
    c3.markdown(f"<div class='card'><div class='small-muted'>Voltage</div><div class='kpi'>{latest['voltage_v']:.2f} V</div></div>", unsafe_allow_html=True)
    st.markdown("### Historical")
    start = st.date_input("Start date", room_df['timestamp'].dt.date.min())
    end = st.date_input("End date", room_df['timestamp'].dt.date.max())
    start_time = st.time_input("Start time", value=time(0,0))
    end_time = st.time_input("End time", value=time(23,59))
    start_dt = datetime.combine(start,start_time)
    end_dt = datetime.combine(end,end_time)
    mask = (room_df['timestamp']>=pd.to_datetime(start_dt)) & (room_df['timestamp']<=pd.to_datetime(end_dt))
    filtered = room_df.loc[mask]
    if filtered.empty:
        st.warning("No data in selected range.")
    else:
        st.line_chart(filtered.set_index('timestamp')[['power_w']])
        st.line_chart(filtered.set_index('timestamp')[['current_a']])
        energy_kwh = (filtered['power_w'].sum()/60)/1000
        st.markdown(f"<div class='card'><div class='small-muted'>Energy (kWh)</div><div class='kpi'>{energy_kwh:.3f}</div><div class='small-muted'>Est. Cost: {energy_kwh*12:.2f} BDT</div></div>", unsafe_allow_html=True)
    # Devices with icons and colored status
    st.markdown("### Devices")
    devices = load_devices()
    room_devs = [d for d in devices if d['room']==room]
    for d in room_devs:
        status = d.get('status','OFF')
        badge = "<span class='status-badge status-on'>ON</span>" if status=="ON" else "<span class='status-badge status-off'>OFF</span>"
        icon = d.get('icon','🔌')
        st.markdown(f"<div class='card device-row'><div style='display:flex;justify-content:space-between;align-items:center'><div><b>{icon} {d['name']}</b><div class='small-muted'>{d['device_id']} • {d['type']}</div></div><div style='text-align:right'>{badge}</div></div></div>", unsafe_allow_html=True)
        cols = st.columns([1,1,1,1])
        if cols[0].button("Toggle", key="tg_"+d['device_id']):
            d['status'] = "ON" if d.get('status','OFF')=="OFF" else "OFF"
            save_devices(devices)
            st.experimental_rerun()
        cols[1].write("")
        cols[2].write("")
        cols[3].write("")

# --- Devices registry with icons
elif page == "Devices":
    st.title("🔧 Device Registry")
    devices = load_devices()
    st.markdown("#### Existing devices")
    for d in devices:
        badge = "<span class='status-badge status-on'>ON</span>" if d.get('status')=="ON" else "<span class='status-badge status-off'>OFF</span>"
        st.markdown(f"<div class='card'><div style='display:flex;justify-content:space-between;align-items:center'><div><b>{d.get('icon','🔌')} {d['name']}</b><div class='small-muted'>{d['device_id']} • {d['room']} • {d['type']}</div></div><div>{badge}</div></div></div>", unsafe_allow_html=True)
        c1,c2 = st.columns([1,1])
        if c1.button("Delete", key="del_"+d['device_id']):
            devices = [x for x in devices if x['device_id']!=d['device_id']]
            save_devices(devices)
            st.experimental_rerun()
        if c2.button("Edit", key="edit_"+d['device_id']):
            st.session_state['_edit_device'] = d['device_id']
            st.experimental_rerun()
    st.markdown("---")
    st.markdown("### Add / Edit")
    edit_id = st.session_state.get('_edit_device', None)
    if edit_id:
        dev = next((x for x in devices if x['device_id']==edit_id), {})
    else:
        dev = {}
    device_id = st.text_input("Device ID", value=dev.get('device_id',""))
    name = st.text_input("Name", value=dev.get('name',""))
    room = st.selectbox("Assign to Room", sorted(df['room'].unique()), index=0)
    dtype = st.selectbox("Type", ["AC","Light","Outlet","Other"], index=0)
    icon = st.text_input("Icon (emoji)", value=dev.get('icon','🔌'))
    status = st.selectbox("Status", ["OFF","ON"], index=0)
    if st.button("Save"):
        existing = next((x for x in devices if x['device_id']==device_id), None)
        if existing:
            existing.update({"device_id":device_id,"name":name,"room":room,"type":dtype,"icon":icon,"status":status})
        else:
            devices.append({"device_id":device_id,"name":name,"room":room,"type":dtype,"icon":icon,"status":status})
        save_devices(devices)
        if '_edit_device' in st.session_state: del st.session_state['_edit_device']
        st.success("Saved")
        st.experimental_rerun()

# --- Scheduler (same as before) ---
elif page == "Scheduler":
    st.title("⏰ Scheduler")
    sched = load_sched()
    for s in sched:
        st.markdown(f"<div class='card'><b>{s['device_id']}</b> → {s['action']} from {s['start']} to {s['end']} • Repeat daily: {s.get('repeat_daily',False)}</div>", unsafe_allow_html=True)
        if st.button("Delete "+s['id'], key="del_"+s['id']):
            sched = [x for x in sched if x['id']!=s['id']]
            save_sched(sched)
            st.experimental_rerun()
    st.markdown("---")
    devices = load_devices()
    dev_ids = [d['device_id'] for d in devices]
    device = st.selectbox("Device", dev_ids)
    action = st.selectbox("Action", ["ON","OFF"])
    start = st.date_input("Start date", value=pd.to_datetime("2025-11-01").date())
    start_time = st.time_input("Start time", value=time(8,0))
    end = st.date_input("End date", value=pd.to_datetime("2025-11-15").date())
    end_time = st.time_input("End time", value=time(18,0))
    repeat_daily = st.checkbox("Repeat daily", value=True)
    import uuid
    if st.button("Create Schedule"):
        sid = str(uuid.uuid4())[:8]
        sched.append({"id":sid,"device_id":device,"action":action,"start":datetime.combine(start,start_time).isoformat(),"end":datetime.combine(end,end_time).isoformat(),"repeat_daily":repeat_daily})
        save_sched(sched)
        st.success("Schedule created")
        st.experimental_rerun()
    if st.button("Apply schedules now"):
        now = datetime.now()
        applied = 0
        devices = load_devices()
        for s in sched:
            s_start = datetime.fromisoformat(s['start'])
            s_end = datetime.fromisoformat(s['end'])
            if s['repeat_daily']:
                if s_start.date() <= now.date() <= s_end.date():
                    stime = datetime.combine(now.date(), s_start.time())
                    etime = datetime.combine(now.date(), s_end.time())
                    if stime <= now <= etime:
                        for d in devices:
                            if d['device_id']==s['device_id']:
                                d['status'] = s['action']; applied+=1
            else:
                if s_start <= now <= s_end:
                    for d in devices:
                        if d['device_id']==s['device_id']:
                            d['status'] = s['action']; applied+=1
        save_devices(devices)
        st.success(f"Applied {applied} actions")
        st.experimental_rerun()

# --- Control page ---
elif page == "Control":
    st.title("⚡ Manual Control")
    devices = load_devices()
    for d in devices:
        badge = "<span class='status-badge status-on'>ON</span>" if d.get('status')=="ON" else "<span class='status-badge status-off'>OFF</span>"
        st.markdown(f"<div class='card'><div style='display:flex;justify-content:space-between;align-items:center'><div><b>{d.get('icon','🔌')} {d['name']}</b><div class='small-muted'>{d['device_id']} • {d['room']}</div></div><div>{badge}</div></div></div>", unsafe_allow_html=True)
        c1,c2 = st.columns([1,1])
        if c1.button("Toggle "+d['device_id'], key="tg2_"+d['device_id']):
            d['status'] = "ON" if d.get('status','OFF')=="OFF" else "OFF"
            save_devices(devices)
            st.experimental_rerun()
        if c2.button("Set ON "+d['device_id'], key="on_"+d['device_id']):
            d['status'] = "ON"; save_devices(devices); st.experimental_rerun()
