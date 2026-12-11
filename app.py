import json
import streamlit as st
import streamlit.components.v1 as components
from fsm_engine import (
    PRESET_EXAMPLES,
    build_transition_table_rows,
    classify_fsm,
    format_fsm_text,
    generate_random_fsm,
    generate_test_string,
    parse_fsm_text,
    serialize_fsm,
    simulate_string,
)

st.set_page_config(page_title="FSM Simulator (DFA & NFA)", layout="wide")

DEFAULT_PRESET = "String berakhiran '01' (DFA)"

if "fsm_type" not in st.session_state:
    st.session_state.fsm_type = "DFA"
if "fsm_text" not in st.session_state:
    st.session_state.fsm_text = PRESET_EXAMPLES[DEFAULT_PRESET]["text"]
if "test_string" not in st.session_state:
    st.session_state.test_string = PRESET_EXAMPLES[DEFAULT_PRESET]["default_string"]
if "steps" not in st.session_state:
    st.session_state.steps = None
if "step_idx" not in st.session_state:
    st.session_state.step_idx = 0
if "sim_active" not in st.session_state:
    st.session_state.sim_active = False


def render_color_legend() -> None:
    st.markdown(
        """
        <div style="display:flex;flex-wrap:wrap;gap:14px;align-items:center;
        font-size:12.5px;color:#44403c;background:#fafaf9;border:1px solid #e7e5e4;
        border-radius:8px;padding:7px 12px;margin-bottom:6px;">
          <span><span style="display:inline-block;width:13px;height:13px;background:#fde047;
          border:2px solid #b45309;border-radius:50%;vertical-align:middle;margin-right:4px;"></span>
          <b>Kuning</b> = State aktif</span>
          <span><span style="display:inline-block;width:13px;height:13px;background:#fecaca;
          border:2px solid #be123c;border-radius:50%;vertical-align:middle;margin-right:4px;"></span>
          <b>Pink/Merah muda</b> = State aktif saat REJECTED</span>
          <span><span style="display:inline-block;width:13px;height:13px;background:#dcfce7;
          border:2px solid #15803d;border-radius:50%;vertical-align:middle;margin-right:4px;"></span>
          <b>Hijau (lingkaran ganda)</b> = State akhir (F)</span>
          <span><span style="display:inline-block;width:13px;height:13px;background:#ffffff;
          border:2px solid #1c1917;border-radius:50%;vertical-align:middle;margin-right:4px;"></span>
          <b>Putih</b> = State biasa</span>
          <span><span style="display:inline-block;width:16px;height:3px;background:#ca8a04;
          vertical-align:middle;margin-right:4px;"></span>
          <b>Panah kuning</b> = Transisi aktif</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_next_char_highlight(test_str: str, step_idx: int, steps: list | None) -> None:
    if not test_str:
        st.caption("String uji kosong (ε).")
        return

    next_pos = step_idx if steps else 0
    chars_html = []
    for i, ch in enumerate(test_str):
        if i == next_pos and (not steps or step_idx < len(steps) - 1):
            chars_html.append(
                f"<span style='background:#fde047;color:#1c1917;font-weight:700;"
                f"padding:2px 6px;border-radius:4px;border:1px solid #b45309;'>{ch}</span>"
            )
        elif i < next_pos:
            chars_html.append(
                f"<span style='color:#78716c;padding:2px 4px;'>{ch}</span>"
            )
        else:
            chars_html.append(
                f"<span style='color:#1c1917;padding:2px 4px;'>{ch}</span>"
            )

    st.markdown(
        "<div style='font-family:monospace;font-size:14px;padding:5px 10px;"
        "background:#fafaf9;border:1px solid #e7e5e4;border-radius:6px;margin-bottom:8px;'>"
        "Simbol berikutnya: " + " ".join(chars_html) + "</div>",
        unsafe_allow_html=True,
    )


def render_transition_graph(fsm_dict: dict, current_step: dict, is_rejected_end: bool) -> None:
    fsm_json = json.dumps(fsm_dict)
    step_json = json.dumps(current_step)
    rej_json = json.dumps(is_rejected_end)

    html = f"""
    <div style="font-family: system-ui, -apple-system, sans-serif;">
      <div style="font-size: 12.5px; color: #44403c; margin-bottom: 5px;">
        Seret lingkaran <em>state</em> untuk mengatur posisi. Panah masuk kiri = <em>state</em> awal (S).
      </div>
      <svg id="fsmSvg" viewBox="0 0 820 350" style="width: 100%; height: 350px; border: 1px solid #e7e5e4; border-radius: 8px; background: #ffffff; user-select: none;"></svg>
    </div>

    <script>
      (function() {{
        const SVG_NS = "http://www.w3.org/2000/svg";
        const WIDTH = 820;
        const HEIGHT = 350;
        const RADIUS = 26;

        const fsm = {fsm_json};
        const step = {step_json};
        const isRejectedEnd = {rej_json};
        const svg = document.getElementById("fsmSvg");

        const storageKey = "fsm_graph_pos_" + JSON.stringify(fsm.states);
        let positions = {{}};
        try {{
          positions = JSON.parse(sessionStorage.getItem(storageKey) || "{{}}");
        }} catch (e) {{
          positions = {{}};
        }}

        const count = fsm.states.length;
        const cx = WIDTH / 2;
        const cy = HEIGHT / 2 + 8;
        const rx = Math.min(310, Math.max(140, count * 52));
        const ry = Math.min(115, Math.max(80, count * 20));

        fsm.states.forEach((st, idx) => {{
          if (!positions[st]) {{
            if (count === 1) {{
              positions[st] = {{ x: cx, y: cy }};
            }} else {{
              const angle = (2 * Math.PI * idx) / count - Math.PI;
              positions[st] = {{
                x: Math.round(cx + rx * Math.cos(angle)),
                y: Math.round(cy + ry * Math.sin(angle))
              }};
            }}
          }}
        }});

        function savePositions() {{
          try {{
            sessionStorage.setItem(storageKey, JSON.stringify(positions));
          }} catch (e) {{}}
        }}

        function el(tag, attrs = {{}}) {{
          const node = document.createElementNS(SVG_NS, tag);
          for (const [k, v] of Object.entries(attrs)) {{
            node.setAttribute(k, v);
          }}
          return node;
        }}

        let dragging = null;

        function draw() {{
          svg.innerHTML = "";
          const activeSet = new Set(step.active_states || []);
          const acceptSet = new Set(fsm.accept_states || []);
          const usedSet = new Set(
            (step.used_transitions || []).map(t => `${{t.from}}|${{t.symbol}}|${{t.to}}`)
          );

          const defs = el("defs");
          const mNormal = el("marker", {{
            id: "arr-norm", viewBox: "0 0 10 10", refX: "9", refY: "5",
            markerWidth: "7", markerHeight: "7", orient: "auto-start-reverse"
          }});
          mNormal.appendChild(el("path", {{ d: "M 0 1 L 10 5 L 0 9 z", fill: "#44403c" }}));

          const mActive = el("marker", {{
            id: "arr-act", viewBox: "0 0 10 10", refX: "9", refY: "5",
            markerWidth: "7", markerHeight: "7", orient: "auto-start-reverse"
          }});
          mActive.appendChild(el("path", {{ d: "M 0 1 L 10 5 L 0 9 z", fill: "#ca8a04" }}));

          defs.appendChild(mNormal);
          defs.appendChild(mActive);
          svg.appendChild(defs);

          const startPos = positions[fsm.start_state];
          if (startPos) {{
            svg.appendChild(el("line", {{
              x1: startPos.x - RADIUS - 42,
              y1: startPos.y,
              x2: startPos.x - RADIUS - 2,
              y2: startPos.y,
              stroke: "#1c1917",
              "stroke-width": "2",
              "marker-end": "url(#arr-norm)"
            }}));
          }}

          const grouped = new Map();
          for (const edge of fsm.transitions) {{
            const key = `${{edge.from}}->${{edge.to}}`;
            if (!grouped.has(key)) {{
              grouped.set(key, {{ from: edge.from, to: edge.to, symbols: [], active: false }});
            }}
            const item = grouped.get(key);
            if (!item.symbols.includes(edge.symbol)) {{
              item.symbols.push(edge.symbol);
            }}
            if (usedSet.has(`${{edge.from}}|${{edge.symbol}}|${{edge.to}}`)) {{
              item.active = true;
            }}
          }}

          for (const item of grouped.values()) {{
            const p1 = positions[item.from];
            const p2 = positions[item.to];
            if (!p1 || !p2) continue;

            const stroke = item.active ? "#ca8a04" : "#44403c";
            const width = item.active ? "2.6" : "1.6";
            const marker = item.active ? "url(#arr-act)" : "url(#arr-norm)";
            const textVal = item.symbols.join(",");

            if (item.from === item.to) {{
              const d = `M ${{p1.x - 12}} ${{p1.y - RADIUS + 2}} C ${{p1.x - 34}} ${{p1.y - 72}}, ${{p1.x + 34}} ${{p1.y - 72}}, ${{p1.x + 12}} ${{p1.y - RADIUS + 2}}`;
              svg.appendChild(el("path", {{ d, fill: "none", stroke, "stroke-width": width, "marker-end": marker }}));
              const txt = el("text", {{
                x: p1.x, y: p1.y - 64, "text-anchor": "middle",
                "font-size": "13", "font-weight": item.active ? "700" : "500",
                fill: item.active ? "#a16207" : "#1c1917"
              }});
              txt.textContent = textVal;
              svg.appendChild(txt);
            }} else {{
              const dx = p2.x - p1.x;
              const dy = p2.y - p1.y;
              const dist = Math.hypot(dx, dy) || 1;
              const nx = dx / dist;
              const ny = dy / dist;
              const px = -ny;
              const py = nx;

              const curve = grouped.has(`${{item.to}}->${{item.from}}`) ? 24 : 0;
              const x1 = p1.x + nx * RADIUS;
              const y1 = p1.y + ny * RADIUS;
              const x2 = p2.x - nx * (RADIUS + 2);
              const y2 = p2.y - ny * (RADIUS + 2);
              const mx = (x1 + x2) / 2 + px * curve;
              const my = (y1 + y2) / 2 + py * curve;

              const d = curve === 0 ? `M ${{x1}} ${{y1}} L ${{x2}} ${{y2}}` : `M ${{x1}} ${{y1}} Q ${{mx}} ${{my}} ${{x2}} ${{y2}}`;
              svg.appendChild(el("path", {{ d, fill: "none", stroke, "stroke-width": width, "marker-end": marker }}));

              const txt = el("text", {{
                x: mx, y: my - 7, "text-anchor": "middle",
                "font-size": "13", "font-weight": item.active ? "700" : "500",
                fill: item.active ? "#a16207" : "#1c1917"
              }});
              txt.textContent = textVal;
              svg.appendChild(txt);
            }}
          }}

          for (const st of fsm.states) {{
            const pos = positions[st];
            if (!pos) continue;
            const isActive = activeSet.has(st);
            const isAccept = acceptSet.has(st);

            const g = el("g", {{ transform: `translate(${{pos.x}}, ${{pos.y}})`, style: "cursor: grab;" }});
            let fill = isAccept ? "#dcfce7" : "#ffffff";
            let border = isAccept ? "#15803d" : "#1c1917";

            if (isActive) {{
              fill = isRejectedEnd ? "#fecaca" : "#fde047";
              border = isRejectedEnd ? "#be123c" : "#b45309";
            }}

            g.appendChild(el("circle", {{
              r: RADIUS, fill, stroke: border, "stroke-width": isActive ? "2.8" : "1.8"
            }}));

            if (isAccept) {{
              g.appendChild(el("circle", {{
                r: RADIUS - 5, fill: "none", stroke: border, "stroke-width": "1.6"
              }}));
            }}

            const lbl = el("text", {{
              "text-anchor": "middle", "dominant-baseline": "central",
              "font-size": "13", "font-weight": "700", fill: "#1c1917"
            }});
            lbl.textContent = st;
            g.appendChild(lbl);

            g.addEventListener("mousedown", () => {{ dragging = st; }});
            svg.appendChild(g);
          }}
        }}

        svg.addEventListener("mousemove", (e) => {{
          if (!dragging) return;
          const rect = svg.getBoundingClientRect();
          const sx = WIDTH / rect.width;
          const sy = HEIGHT / rect.height;
          positions[dragging] = {{
            x: Math.max(55, Math.min(WIDTH - 55, (e.clientX - rect.left) * sx)),
            y: Math.max(72, Math.min(HEIGHT - 45, (e.clientY - rect.top) * sy))
          }};
          draw();
        }});

        window.addEventListener("mouseup", () => {{
          if (dragging) {{
            dragging = null;
            savePositions();
          }}
        }});

        draw();
      }})();
    </script>
    """
    components.html(html, height=380)


st.markdown("### FSM Simulator (DFA & NFA)")

left_col, right_col = st.columns([1, 1.55], gap="large")

with left_col:
    st.markdown("#### 1. Input Definisi Mesin")

    p_col1, p_col2 = st.columns([2, 1])
    selected_preset = p_col1.selectbox(
        "Preset soal",
        options=list(PRESET_EXAMPLES.keys()),
        label_visibility="collapsed",
    )
    if p_col2.button("Muat", use_container_width=True):
        st.session_state.fsm_text = PRESET_EXAMPLES[selected_preset]["text"]
        st.session_state.test_string = PRESET_EXAMPLES[selected_preset]["default_string"]
        st.session_state.steps = None
        st.session_state.step_idx = 0
        st.session_state.sim_active = False
        st.rerun()

    st.session_state.fsm_text = st.text_area(
        "5-tupel FSM (Q, Sigma, S, F, delta)",
        value=st.session_state.fsm_text,
        height=185,
        label_visibility="collapsed",
    )

    st.session_state.fsm_type = st.radio(
        "Tipe random FSM:",
        options=["DFA", "NFA"],
        index=["DFA", "NFA"].index(st.session_state.fsm_type),
        horizontal=True,
    )

    c_rand, c_create = st.columns(2)
    if c_rand.button("Random FSM", use_container_width=True):
        rand_fsm = generate_random_fsm(st.session_state.fsm_type)
        st.session_state.fsm_text = format_fsm_text(rand_fsm)
        st.session_state.steps = None
        st.session_state.step_idx = 0
        st.session_state.sim_active = False
        st.rerun()

    if c_create.button("Parse / Render", type="primary", use_container_width=True):
        st.session_state.steps = None
        st.session_state.step_idx = 0
        st.session_state.sim_active = False
        st.rerun()

    fsm, errors = parse_fsm_text(st.session_state.fsm_text)
    if errors:
        st.error("Perbaiki definisi FSM:")
        for err in errors:
            st.write(f"- {err}")
        st.stop()

    classification = classify_fsm(fsm)
    if classification["level"] == "success":
        st.success(f"**{classification['label']}** — {classification['reason']}")
    else:
        st.info(f"**{classification['label']}** — {classification['reason']}")

with right_col:
    st.markdown("#### 3. Simulator Pengujian String")

    st.session_state.test_string = st.text_input(
        "String uji",
        value=st.session_state.test_string,
        placeholder="Ketik string uji, misal: aabb atau 1101",
        label_visibility="collapsed",
    )

    g_col1, g_col2, g_col3 = st.columns(3)
    if g_col1.button("Random string", use_container_width=True):
        st.session_state.test_string = generate_test_string(fsm, "random")
        st.session_state.steps = simulate_string(fsm, st.session_state.test_string)
        st.session_state.step_idx = 0
        st.session_state.sim_active = True
        st.rerun()

    if g_col2.button("Acceptable string", use_container_width=True):
        st.session_state.test_string = generate_test_string(fsm, "acceptable")
        st.session_state.steps = simulate_string(fsm, st.session_state.test_string)
        st.session_state.step_idx = 0
        st.session_state.sim_active = True
        st.rerun()

    if g_col3.button("Unacceptable string", use_container_width=True):
        st.session_state.test_string = generate_test_string(fsm, "unacceptable")
        st.session_state.steps = simulate_string(fsm, st.session_state.test_string)
        st.session_state.step_idx = 0
        st.session_state.sim_active = True
        st.rerun()

    b_reset, b_back, b_next, b_all = st.columns(4)
    btn_reset = b_reset.button("Start / Reset", use_container_width=True)
    btn_back = b_back.button("Step Backward", use_container_width=True)
    btn_next = b_next.button("Step Forward", use_container_width=True)
    btn_all = b_all.button("Run All", use_container_width=True)

    if btn_reset:
        st.session_state.steps = simulate_string(fsm, st.session_state.test_string)
        st.session_state.step_idx = 0
        st.session_state.sim_active = True
    elif btn_back:
        if not st.session_state.sim_active or st.session_state.steps is None:
            st.session_state.steps = simulate_string(fsm, st.session_state.test_string)
            st.session_state.sim_active = True
        if st.session_state.step_idx > 0:
            st.session_state.step_idx -= 1
    elif btn_next:
        if not st.session_state.sim_active or st.session_state.steps is None:
            st.session_state.steps = simulate_string(fsm, st.session_state.test_string)
            st.session_state.sim_active = True
        elif st.session_state.step_idx < len(st.session_state.steps) - 1:
            st.session_state.step_idx += 1
    elif btn_all:
        st.session_state.steps = simulate_string(fsm, st.session_state.test_string)
        st.session_state.step_idx = len(st.session_state.steps) - 1
        st.session_state.sim_active = True

    render_next_char_highlight(
        st.session_state.test_string,
        st.session_state.step_idx,
        st.session_state.steps if st.session_state.sim_active else None,
    )

    is_rejected_end = False
    if st.session_state.sim_active and st.session_state.steps:
        steps = st.session_state.steps
        current = steps[st.session_state.step_idx]
        active_str = ", ".join(current["active_states"]) if current["active_states"] else "∅"
        is_rejected_end = (
            current["status"] in {"REJECTED", "INVALID_SYMBOL"}
            and st.session_state.step_idx == len(steps) - 1
        )

        if current["status"] == "ACCEPTED":
            st.success(f"ACCEPTED — State aktif: [{active_str}]")
        elif current["status"] in {"REJECTED", "INVALID_SYMBOL"}:
            st.error(f"REJECTED — State aktif: [{active_str}]")
        else:
            st.info(
                f"Langkah {current['step_index']}/{len(steps) - 1} — "
                f"State aktif: [{active_str}] | Sisa string: '{current['remaining_input'] or 'ε'}'"
            )
    else:
        current = {
            "step_index": 0,
            "char_index": 0,
            "char_read": "",
            "remaining_input": st.session_state.test_string,
            "active_states": [fsm.start_state],
            "used_transitions": [],
            "status": "READY",
        }

    st.markdown("#### 2. Visualisasi Diagram Grafis")
    render_color_legend()
    render_transition_graph(serialize_fsm(fsm), current, is_rejected_end)

with st.expander("Tabel Transisi & Riwayat Langkah Simulasi (Untuk Laporan)"):
    st.markdown("**Tabel Transisi Otomatis**")
    st.dataframe(build_transition_table_rows(fsm), use_container_width=True, hide_index=True)

    if st.session_state.sim_active and st.session_state.steps:
        st.markdown("**Riwayat Langkah Simulasi (Step Log)**")
        log_rows = []
        for s in st.session_state.steps:
            trans_str = (
                ", ".join(
                    f"{t['from']} --({t['symbol']})--> {t['to']}"
                    for t in s["used_transitions"]
                )
                if s["used_transitions"]
                else "—"
            )
            log_rows.append(
                {
                    "Langkah": s["step_index"],
                    "Simbol Dibaca": s["char_read"] if s["char_read"] else "Awal",
                    "Transisi": trans_str,
                    "State Aktif": ", ".join(s["active_states"]) if s["active_states"] else "∅",
                    "Sisa String": s["remaining_input"] if s["remaining_input"] else "—",
                    "Status": s["status"],
                }
            )
        st.dataframe(log_rows, use_container_width=True, hide_index=True)