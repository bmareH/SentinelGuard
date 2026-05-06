import sys
import os
from time import time
import uuid

# Ensure Python can find the ml_model package next door
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
print(f"DEBUG: Python is looking in: {sys.path[-1]}")

import logging
import asyncio

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# Import Utilities & Core Systems
from backend.dependencies import (
    alert_manager,
    event_collector,
    analyzer,
    file_monitor,
    network_monitor,
    process_monitor
)
from backend.utils.config import config
from backend.utils.websocket_manager import manager as ws_manager

# Import Routes
from backend.routes import auth_routes, monitoring_routes, alerts_routes, scan_routes


logger = logging.getLogger(__name__)

# ---------------------------------------------------------
# 2. WEBSOCKET CALLBACK
# ---------------------------------------------------------
main_loop = None

def websocket_alert_callback(alert: dict):
    global main_loop
    try:
        if main_loop and main_loop.is_running():
            main_loop.call_soon_threadsafe(
                lambda: asyncio.create_task(ws_manager.broadcast(alert))
            )
    except Exception as e:
        logger.error(f"WebSocket Callback Error: {e}")

alert_manager.subscribe(websocket_alert_callback)

# ---------------------------------------------------------
# 3. PRINT WATCH PATHS
# ---------------------------------------------------------
print(f"[*] DEBUG: SentinelGuard is currently watching: {config.WATCH_PATHS}")

# ---------------------------------------------------------
# 4. THE CENTRAL THREAT DETECTION LOOP
# ---------------------------------------------------------
# --- Ensure these are imported at the top of main.py ---
# import uuid
# from time import time

async def threat_detection_loop():
    print(">>> SUCCESS: Central Threat Detection Engine activated.")
    while True:
        try: # --- OUTER SAFETY NET ---
            events = event_collector.flush_events()
            if events:
                # Broadcast raw events for live activity feed
                for event in events:
                    await ws_manager.broadcast({"type": "event", "payload": event})
                
                # --- INNER BRAIN TEST ---
                try: 
                    analysis = analyzer.analyze_behavior(events)
                    
                    # Normalize the threat level for reliable checking
                    threat_level = analysis.get('threat_level', 'none').lower()
                    print(f"\n[🧠 BRAIN DECISION] Score: {analysis.get('confidence_score')} | Level: {threat_level}")
                    
                    if analysis.get('matched_rules'):
                        rules_list = [r['rule'] for r in analysis['matched_rules']]
                        print(f"   -> Rules Tripped: {rules_list}")
                        
                        # UPDATED: Included 'low' so your beaconing test triggers the log/alert
                        if threat_level in ['low', 'medium', 'high', 'critical']:
                            # Prepare the alert payload for the React Frontend
                            alert_payload = {
                                "id": str(uuid.uuid4()),
                                "severity": threat_level.upper(), # Matches LiveAlerts_3.js 'severity'
                                "message": analysis.get('explanation', 'Suspicious activity detected'), # Matches 'message'
                                "source": "Heuristic Engine",
                                "timestamp": time()
                            }
                            
                            # CRITICAL: Broadcast with type "alert" to trigger the Frontend listener
                            await ws_manager.broadcast({"type": "alert", "payload": alert_payload})
                            
                            # This log will now appear for beaconing (low) and encryption (critical)
                            print(f"📡 SENT TO FRONTEND: {alert_payload['message']}")
                            
                except Exception as e:
                    print(f"\n[💥 BRAIN CRASHED] Error during analysis: {e}")

        except Exception as main_e:
            print(f"[!] Engine loop error: {main_e}")

        # Wait 5 seconds before the next check
        await asyncio.sleep(5)

# ---------------------------------------------------------
# 5. APP LIFESPAN
# ---------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- THE QUARANTINE ZONE ---
    # Watch a dedicated test folder in your root directory so the server doesn't auto-reload
    test_path = r"C:\Users\Heramb\Coding_Folder\SEM2_CAPSTONE\SentinelGuard\Sentinel_Test"
    file_monitor.watched_paths = [test_path]
    print(f"[*] CAMERA RESET. STRICTLY WATCHING: {file_monitor.watched_paths}")
    
    # Initialize monitors
    file_monitor.start()
    network_monitor.start()
    process_monitor.start()
    # ... (rest of lifespan)
    # ... (rest of lifespan remains exactly the same)
    
    detection_task = asyncio.create_task(threat_detection_loop())
    yield 
    
    # Cleanup on shutdown
    detection_task.cancel()
    file_monitor.stop()
    network_monitor.stop()
    process_monitor.stop()

# ---------------------------------------------------------
# 6. FASTAPI APP INITIALIZATION
# ---------------------------------------------------------
app = FastAPI(lifespan=lifespan, title="SentinelGuard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost", "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(monitoring_routes.router, prefix="/api/monitoring", tags=["Monitoring"])
app.include_router(alerts_routes.router, prefix="/api/alerts", tags=["Alerts"])
app.include_router(scan_routes.router, prefix="/api/scan", tags=["Scanning"])

# ---------------------------------------------------------
# 8. WEBSOCKET ENDPOINT
# ---------------------------------------------------------
# backend/main.py

@app.websocket("/ws/alerts")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket) # Use the imported ws_manager
    try:
        while True:
            # Keep connection alive by waiting for pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)