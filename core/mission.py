"""MAVLink-färdplan, QGC .plan / .waypoints och (SITL-)geofence."""
from __future__ import annotations

import time

from core.plan import Plan

FENCE_TYPE_ALT_AND_CIRCLE = 3
FENCE_ACTION_RTL = 1


def _item(master, seq: int, command: int, p1=0, p2=0, p3=0, p4=0, lat=0.0, lon=0.0, alt=0.0, frame=None):
    from pymavlink import mavutil

    if frame is None:
        frame = mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT
    return master.mav.mission_item_int_encode(
        master.target_system,
        master.target_component,
        seq,
        frame,
        command,
        0,
        1,
        float(p1),
        float(p2),
        float(p3),
        float(p4),
        int(round(lat * 1e7)),
        int(round(lon * 1e7)),
        float(alt),
        mavutil.mavlink.MAV_MISSION_TYPE_MISSION,
    )


def build_mission_items(master, plan: Plan) -> list:
    """Index 0 är hem (ignoreras av ArduPilot vid uppladdning, krävs av protokollet)."""
    from pymavlink import mavutil

    M = mavutil.mavlink
    frame_do = M.MAV_FRAME_MISSION
    items = []
    items.append(_item(master, 0, M.MAV_CMD_NAV_WAYPOINT, lat=plan.home_lat, lon=plan.home_lon, alt=0))
    items.append(
        _item(
            master,
            1,
            M.MAV_CMD_NAV_TAKEOFF,
            lat=plan.home_lat,
            lon=plan.home_lon,
            alt=plan.survey_alt_m,
        )
    )
    items.append(_item(master, 2, M.MAV_CMD_DO_CHANGE_SPEED, p1=1, p2=plan.speed_m_s, frame=frame_do))
    seq = 3
    last_yaw = None
    if plan.mode == "ledning":
        items.append(
            _item(
                master,
                seq,
                M.MAV_CMD_CONDITION_YAW,
                p1=plan.points[0].aircraft_yaw_deg if plan.points else plan.aircraft_yaw_deg,
                p2=30,
                p3=0,
                p4=0,
                frame=frame_do,
            )
        )
        seq += 1
        last_yaw = plan.points[0].aircraft_yaw_deg if plan.points else plan.aircraft_yaw_deg

    for pt in plan.points:
        if plan.mode == "ledning" and last_yaw is not None and abs(pt.aircraft_yaw_deg - last_yaw) > 1.0:
            items.append(
                _item(
                    master,
                    seq,
                    M.MAV_CMD_CONDITION_YAW,
                    p1=pt.aircraft_yaw_deg,
                    p2=30,
                    p3=0,
                    p4=0,
                    frame=frame_do,
                )
            )
            seq += 1
            last_yaw = pt.aircraft_yaw_deg
        yaw = pt.aircraft_yaw_deg if plan.mode == "ledning" else 0
        items.append(
            _item(
                master,
                seq,
                M.MAV_CMD_NAV_WAYPOINT,
                p1=pt.hold_s,
                p2=2.0,
                p3=0,
                p4=yaw,
                lat=pt.lat,
                lon=pt.lon,
                alt=pt.alt_m,
            )
        )
        seq += 1
        if plan.mode == "ledning":
            items.append(
                _item(master, seq, M.MAV_CMD_DO_DIGICAM_CONTROL, p1=0, p2=0, p3=0, p4=0, frame=frame_do)
            )
            seq += 1
    if plan.rtl_at_end:
        items.append(_item(master, seq, M.MAV_CMD_NAV_RETURN_TO_LAUNCH))
    for i, it in enumerate(items):
        it.seq = i
    patch_digicam_items(items)
    return items


def patch_digicam_items(items) -> None:
    from pymavlink import mavutil

    for it in items:
        if it.command == mavutil.mavlink.MAV_CMD_DO_DIGICAM_CONTROL:
            it.x = 1
            it.y = 0
            it.z = 0


# Bakåtkompatibelt alias
_patch_digicam_items = patch_digicam_items


def mission_items_as_dicts(plan: Plan) -> list[dict]:
    """Samma färdplan som MAVLink, utan att kräva en ansluten master (för export)."""
    from pymavlink import mavutil

    class _Dummy:
        target_system = 1
        target_component = 1

        class mav:
            @staticmethod
            def mission_item_int_encode(*args, **kwargs):
                # Vi behöver bara fälten till QGC-exporten, så bygg ett enkelt objekt.
                return None

    # Bygg via samma logik men som rena dicts, så exporten inte beror på en dummy-MAVLink.
    M = mavutil.mavlink
    FRAME_REL = int(M.MAV_FRAME_GLOBAL_RELATIVE_ALT)
    FRAME_DO = int(M.MAV_FRAME_MISSION)
    rows: list[dict] = []

    def add(command, frame, params):
        rows.append({"command": int(command), "frame": int(frame), "params": list(params)})

    add(M.MAV_CMD_NAV_WAYPOINT, FRAME_REL, [0, 0, 0, 0, plan.home_lat, plan.home_lon, 0])
    add(M.MAV_CMD_NAV_TAKEOFF, FRAME_REL, [0, 0, 0, 0, plan.home_lat, plan.home_lon, plan.survey_alt_m])
    add(M.MAV_CMD_DO_CHANGE_SPEED, FRAME_DO, [1, plan.speed_m_s, 0, 0, 0, 0, 0])
    last_yaw = None
    if plan.mode == "ledning":
        yaw0 = plan.points[0].aircraft_yaw_deg if plan.points else plan.aircraft_yaw_deg
        add(M.MAV_CMD_CONDITION_YAW, FRAME_DO, [yaw0, 30, 0, 0, 0, 0, 0])
        last_yaw = yaw0
    for pt in plan.points:
        if plan.mode == "ledning" and last_yaw is not None and abs(pt.aircraft_yaw_deg - last_yaw) > 1.0:
            add(M.MAV_CMD_CONDITION_YAW, FRAME_DO, [pt.aircraft_yaw_deg, 30, 0, 0, 0, 0, 0])
            last_yaw = pt.aircraft_yaw_deg
        yaw = pt.aircraft_yaw_deg if plan.mode == "ledning" else 0
        add(M.MAV_CMD_NAV_WAYPOINT, FRAME_REL, [pt.hold_s, 2.0, 0, yaw, pt.lat, pt.lon, pt.alt_m])
        if plan.mode == "ledning":
            add(M.MAV_CMD_DO_DIGICAM_CONTROL, FRAME_DO, [0, 0, 0, 0, 1, 0, 0])
    if plan.rtl_at_end:
        add(M.MAV_CMD_NAV_RETURN_TO_LAUNCH, FRAME_REL, [0, 0, 0, 0, 0, 0, 0])
    return rows


def to_qgc_plan(plan: Plan, name: str = "SO1V6") -> dict:
    items = []
    jump = 1
    for row in mission_items_as_dicts(plan)[1:]:  # hoppa över hem-index 0
        cmd = row["command"]
        params = row["params"]
        alt = params[6]
        items.append(
            {
                "AMSLAltAboveTerrain": None,
                "Altitude": alt,
                "AltitudeMode": 1,
                "autoContinue": True,
                "command": cmd,
                "doJumpId": jump,
                "frame": row["frame"],
                "params": params,
                "type": "SimpleItem",
            }
        )
        jump += 1
    return {
        "fileType": "Plan",
        "groundStation": "SO1V6-ruttplanerare",
        "version": 1,
        "geoFence": {
            "circles": [
                {
                    "center": [plan.home_lat, plan.home_lon],
                    "radius": plan.geofence_radius_m,
                    "inclusion": True,
                }
            ],
            "polygons": [],
            "version": 2,
        },
        "rallyPoints": {"points": [], "version": 2},
        "mission": {
            "cruiseSpeed": plan.speed_m_s,
            "firmwareType": 3,
            "globalPlanAltitudeMode": 1,
            "hoverSpeed": plan.speed_m_s,
            "items": items,
            "plannedHomePosition": [plan.home_lat, plan.home_lon, plan.home_alt_m],
            "vehicleType": 2,
            "version": 2,
            "plannedHomePositionName": name,
        },
    }


def to_waypoints(plan: Plan) -> str:
    """QGC WPL 110. Geofencen finns i .plan-filen, inte i det här formatet."""
    lines = ["QGC WPL 110"]
    rows = mission_items_as_dicts(plan)
    for i, row in enumerate(rows):
        params = row["params"]
        current = 1 if i == 0 else 0
        # index  current  frame  command  p1 p2 p3 p4  lat lon alt  autocontinue
        lines.append(
            "\t".join(
                [
                    str(i),
                    str(current),
                    str(row["frame"]),
                    str(row["command"]),
                    f"{params[0]:.8g}",
                    f"{params[1]:.8g}",
                    f"{params[2]:.8g}",
                    f"{params[3]:.8g}",
                    f"{params[4]:.8f}" if params[4] else "0",
                    f"{params[5]:.8f}" if params[5] else "0",
                    f"{params[6]:.8f}",
                    "1",
                ]
            )
        )
    return "\n".join(lines) + "\n"


def validate_qgc_plan(doc: dict) -> list[str]:
    """Returnerar en lista fel; tom lista = OK."""
    errs: list[str] = []
    if not isinstance(doc, dict):
        return ["Planen är inte ett JSON-objekt."]
    if doc.get("fileType") != "Plan":
        errs.append(f"fileType ska vara 'Plan', inte {doc.get('fileType')!r}")
    if doc.get("version") != 1:
        errs.append(f"version ska vara 1, inte {doc.get('version')!r}")
    mission = doc.get("mission")
    if not isinstance(mission, dict):
        errs.append("saknar mission")
        return errs
    items = mission.get("items")
    if not isinstance(items, list) or not items:
        errs.append("mission.items saknas eller är tom")
    else:
        for i, it in enumerate(items):
            if not isinstance(it, dict):
                errs.append(f"item {i} är inte ett objekt")
                continue
            if "command" not in it or "params" not in it:
                errs.append(f"item {i} saknar command/params")
            elif not isinstance(it["params"], list) or len(it["params"]) != 7:
                errs.append(f"item {i} params ska ha 7 värden")
    fence = doc.get("geoFence")
    if not isinstance(fence, dict) or not fence.get("circles"):
        errs.append("geoFence.circles saknas")
    return errs


def upload_mission(master, items, timeout: float = 30.0, log=print) -> None:
    from pymavlink import mavutil

    typ = mavutil.mavlink.MAV_MISSION_TYPE_MISSION
    log(f"Rensar gammal färdplan och laddar upp {len(items)} punkter (inkl. hem på index 0) ...")
    master.mav.mission_clear_all_send(master.target_system, master.target_component, typ)
    ack = master.recv_match(type="MISSION_ACK", blocking=True, timeout=3)
    if ack is not None:
        log(f"  clear ACK type={ack.type}")
    time.sleep(0.3)
    master.mav.mission_count_send(master.target_system, master.target_component, len(items), typ)
    pending = set(range(len(items)))
    t0 = time.time()
    while pending:
        if time.time() - t0 > timeout:
            raise RuntimeError(f"Timeout vid uppladdning, kvar: {sorted(pending)}")
        msg = master.recv_match(
            type=["MISSION_REQUEST", "MISSION_REQUEST_INT", "MISSION_ACK"],
            blocking=True,
            timeout=1.0,
        )
        if msg is None:
            continue
        kind = msg.get_type()
        if kind == "MISSION_ACK":
            if not pending and msg.type == mavutil.mavlink.MAV_MISSION_ACCEPTED:
                log("  Uppladdning accepterad.")
                return
            if msg.type != mavutil.mavlink.MAV_MISSION_ACCEPTED and getattr(msg, "mission_type", typ) == typ:
                raise RuntimeError(f"Färdplanen avvisades: MISSION_ACK type={msg.type}")
            continue
        seq = int(msg.seq)
        if seq < 0 or seq >= len(items):
            log(f"  (oväntad förfrågan om seq {seq}, hoppar över)")
            continue
        items[seq].pack(master.mav)
        master.mav.send(items[seq])
        pending.discard(seq)
        log(f"  skickade {seq}/{len(items)-1}  cmd={items[seq].command}")
        t0 = time.time()
    ack = master.recv_match(type="MISSION_ACK", blocking=True, timeout=5)
    if ack is None:
        log("  (ingen slut-ACK, fortsätter ändå)")
    elif ack.type != mavutil.mavlink.MAV_MISSION_ACCEPTED:
        raise RuntimeError(f"Färdplanen avvisades: type={ack.type}")
    else:
        log("  Uppladdning accepterad.")
    master.mav.mission_set_current_send(master.target_system, master.target_component, 0)


def set_sim_geofence(master, plan: Plan, get_param, set_param, command_long, log=print) -> dict:
    """Sätter cirkel + maxhöjd i SITL. Rör inte den riktiga FC:n."""
    from pymavlink import mavutil

    previous = {}
    updates = {
        "FENCE_TYPE": float(FENCE_TYPE_ALT_AND_CIRCLE),
        "FENCE_RADIUS": float(plan.geofence_radius_m),
        "FENCE_ALT_MAX": float(plan.geofence_alt_max_m),
        "FENCE_ACTION": float(FENCE_ACTION_RTL),
        "FENCE_ENABLE": 1.0,
    }
    log(
        "Sätter geofence i SITL "
        f"(cirkel {plan.geofence_radius_m:.0f} m, max {plan.geofence_alt_max_m:.0f} m) ..."
    )
    for name, value in updates.items():
        old = get_param(master, name, timeout=2.0)
        previous[name] = old
        set_param(master, name, value)
    command_long(master, mavutil.mavlink.MAV_CMD_DO_FENCE_ENABLE, 1)
    return previous
