import random
from collections import deque
from dataclasses import dataclass
from typing import Any, Dict, List, Set, Tuple

PRESET_EXAMPLES: Dict[str, Dict[str, Any]] = {
    "String berakhiran '01' (DFA)": {
        "default_string": "1101",
        "text": """Q: q0, q1, q2
Sigma: 0, 1
S: q0
F: q2
delta:
q0, 0 -> q1
q0, 1 -> q0
q1, 0 -> q1
q1, 1 -> q2
q2, 0 -> q1
q2, 1 -> q0
""",
    },
    "Jumlah '0' genap (DFA)": {
        "default_string": "0100",
        "text": """Q: q_even, q_odd
Sigma: 0, 1
S: q_even
F: q_even
delta:
q_even, 0 -> q_odd
q_even, 1 -> q_even
q_odd, 0 -> q_even
q_odd, 1 -> q_odd
""",
    },
    "Pola 'aabb' (DFA)": {
        "default_string": "aabb",
        "text": """Q: q0, q1, q2, q3, q4, dead
Sigma: a, b
S: q0
F: q4
delta:
q0, a -> q1
q0, b -> dead
q1, a -> q2
q1, b -> dead
q2, a -> dead
q2, b -> q3
q3, a -> dead
q3, b -> q4
q4, a -> dead
q4, b -> dead
dead, a -> dead
dead, b -> dead
""",
    },
    "NFA: mengandung substring '101'": {
        "default_string": "11010",
        "text": """Q: q0, q1, q2, q3
Sigma: 0, 1
S: q0
F: q3
delta:
q0, 0 -> q0
q0, 1 -> q0, q1
q1, 0 -> q2
q2, 1 -> q3
q3, 0 -> q3
q3, 1 -> q3
""",
    },
}


@dataclass
class FSMDefinition:
    states: List[str]
    alphabet: List[str]
    start_state: str
    accept_states: Set[str]
    transitions: Dict[Tuple[str, str], List[str]]


def _split_items(raw_text: str) -> List[str]:
    cleaned = raw_text.strip().strip("{}").strip("[]")
    if not cleaned:
        return []
    return [item.strip() for item in cleaned.split(",") if item.strip()]


def parse_fsm_text(text: str) -> Tuple[FSMDefinition | None, List[str]]:
    errors: List[str] = []
    states: List[str] = []
    alphabet: List[str] = []
    start_state = ""
    accept_states: Set[str] = set()
    transitions: Dict[Tuple[str, str], List[str]] = {}
    in_delta = False

    for line_no, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue

        lower = line.lower()
        if lower.startswith("delta:") or lower.startswith("δ:"):
            in_delta = True
            after_colon = line.split(":", 1)[1].strip()
            if not after_colon:
                continue
            line = after_colon

        if not in_delta:
            if ":" not in line:
                errors.append(f"Baris {line_no}: gunakan format 'Kunci: nilai' (contoh: Q: q0, q1).")
                continue
            key, val = [part.strip() for part in line.split(":", 1)]
            k = key.lower()

            if k in {"q", "states", "himpunan state"}:
                states = _split_items(val)
            elif k in {"sigma", "alphabet", "input", "e", "himpunan input"}:
                alphabet = [s for s in _split_items(val) if s not in {"$", "eps", "epsilon", "ε"}]
            elif k in {"s", "start", "q0", "state awal"}:
                start_state = val.strip("{} ")
            elif k in {"f", "accept", "final", "state akhir"}:
                accept_states = set(_split_items(val))
            else:
                errors.append(f"Baris {line_no}: kunci '{key}' tidak dikenali.")
        else:
            sep = "->" if "->" in line else ("→" if "→" in line else None)
            if not sep:
                errors.append(
                    f"Baris {line_no}: format transisi harus memakai '->' (contoh: q0, 0 -> q1)."
                )
                continue

            left, right = [part.strip() for part in line.split(sep, 1)]
            left_parts = [p.strip() for p in left.split(",")]
            if len(left_parts) != 2:
                errors.append(f"Baris {line_no}: bagian kiri transisi harus 'state, simbol'.")
                continue

            src_state, symbol = left_parts
            if symbol in {"$", "eps", "epsilon", "ε"}:
                errors.append(
                    f"Baris {line_no}: transisi epsilon ('{symbol}') tidak dipakai karena tugas fokus pada DFA dan NFA."
                )
                continue

            targets = _split_items(right)
            if not targets:
                errors.append(f"Baris {line_no}: state tujuan transisi tidak boleh kosong.")
                continue

            key_pair = (src_state, symbol)
            existing = transitions.setdefault(key_pair, [])
            for t in targets:
                if t not in existing:
                    existing.append(t)

    state_set = set(states)
    if not states:
        errors.append("Himpunan state (Q) wajib diisi.")
    if not alphabet:
        errors.append("Himpunan simbol input (Sigma) wajib diisi.")
    if not start_state:
        errors.append("State awal (S) wajib diisi.")
    elif start_state not in state_set:
        errors.append(f"State awal '{start_state}' tidak ada di dalam Q.")

    invalid_accept = accept_states - state_set
    if invalid_accept:
        errors.append(f"State akhir {sorted(invalid_accept)} tidak ada di dalam Q.")

    alphabet_set = set(alphabet)
    for (src, sym), targets in transitions.items():
        if src not in state_set:
            errors.append(f"State asal transisi '{src}' tidak ada di Q.")
        if sym not in alphabet_set:
            errors.append(f"Simbol transisi '{sym}' tidak ada di Sigma.")
        for t in targets:
            if t not in state_set:
                errors.append(f"State tujuan transisi '{t}' tidak ada di Q.")

    if errors:
        return None, errors

    return (
        FSMDefinition(
            states=states,
            alphabet=alphabet,
            start_state=start_state,
            accept_states=accept_states,
            transitions=transitions,
        ),
        [],
    )


def format_fsm_text(fsm: FSMDefinition) -> str:
    lines = [
        f"Q: {', '.join(fsm.states)}",
        f"Sigma: {', '.join(fsm.alphabet)}",
        f"S: {fsm.start_state}",
        f"F: {', '.join(sorted(fsm.accept_states))}",
        "delta:",
    ]
    for (src, sym), targets in fsm.transitions.items():
        for tgt in targets:
            lines.append(f"{src}, {sym} -> {tgt}")
    return "\n".join(lines) + "\n"


def classify_fsm(fsm: FSMDefinition) -> Dict[str, str]:
    for st in fsm.states:
        for sym in fsm.alphabet:
            targets = fsm.transitions.get((st, sym), [])
            if len(targets) != 1:
                return {
                    "label": "NFA (Non-deterministic FA)",
                    "level": "info",
                    "reason": (
                        f"State '{st}' pada simbol '{sym}' memiliki {len(targets)} tujuan "
                        "(DFA mensyaratkan tepat 1 tujuan untuk setiap state dan simbol)."
                    ),
                }

    return {
        "label": "DFA (Deterministic FA)",
        "level": "success",
        "reason": "Setiap state dan setiap simbol di Sigma memiliki tepat 1 state tujuan.",
    }


def build_transition_table_rows(fsm: FSMDefinition) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    for st in fsm.states:
        tags = []
        if st == fsm.start_state:
            tags.append("→ Start")
        if st in fsm.accept_states:
            tags.append("* Accept")
        state_header = f"{st} ({', '.join(tags)})" if tags else st

        row: Dict[str, str] = {"State": state_header}
        for sym in fsm.alphabet:
            tgts = fsm.transitions.get((st, sym), [])
            row[sym] = ", ".join(tgts) if tgts else "—"
        rows.append(row)
    return rows


def generate_random_fsm(fsm_type: str = "DFA") -> FSMDefinition:
    fsm_type = fsm_type.upper()
    states = ["q0", "q1", "q2"]
    alphabet = ["0", "1"]
    start_state = "q0"
    accept_states = {"q2"}
    transitions: Dict[Tuple[str, str], List[str]] = {}

    if fsm_type == "DFA":
        for s in states:
            for a in alphabet:
                transitions[(s, a)] = [random.choice(states)]
    else:  # NFA
        for s in states:
            for a in alphabet:
                k = random.choice([0, 1, 2])
                chosen = random.sample(states, k=min(k, len(states)))
                if chosen:
                    transitions[(s, a)] = chosen
        if not transitions.get(("q0", "0")):
            transitions[("q0", "0")] = ["q1"]

    return FSMDefinition(
        states=states,
        alphabet=alphabet,
        start_state=start_state,
        accept_states=accept_states,
        transitions=transitions,
    )


def evaluate_acceptance(fsm: FSMDefinition, active_states: List[str]) -> str:
    return "ACCEPTED" if any(s in fsm.accept_states for s in active_states) else "REJECTED"


def simulate_string(fsm: FSMDefinition, test_string: str) -> List[Dict[str, Any]]:
    steps: List[Dict[str, Any]] = []
    current_states = [fsm.start_state]
    alphabet_set = set(fsm.alphabet)

    initial_status = (
        evaluate_acceptance(fsm, current_states) if len(test_string) == 0 else "RUNNING"
    )
    steps.append(
        {
            "step_index": 0,
            "char_index": 0,
            "char_read": "",
            "remaining_input": test_string,
            "active_states": current_states,
            "used_transitions": [],
            "status": initial_status,
        }
    )

    for idx, ch in enumerate(test_string, start=1):
        rem = test_string[idx:]

        if ch not in alphabet_set:
            steps.append(
                {
                    "step_index": idx,
                    "char_index": idx,
                    "char_read": ch,
                    "remaining_input": rem,
                    "active_states": [],
                    "used_transitions": [],
                    "status": "INVALID_SYMBOL",
                }
            )
            break

        next_states: List[str] = []
        used_edges: List[Dict[str, str]] = []

        for st in current_states:
            for tgt in fsm.transitions.get((st, ch), []):
                used_edges.append({"from": st, "symbol": ch, "to": tgt})
                if tgt not in next_states:
                    next_states.append(tgt)

        is_final_step = idx == len(test_string)
        if not next_states:
            status = "REJECTED" if is_final_step else "RUNNING"
        elif is_final_step:
            status = evaluate_acceptance(fsm, next_states)
        else:
            status = "RUNNING"

        steps.append(
            {
                "step_index": idx,
                "char_index": idx,
                "char_read": ch,
                "remaining_input": rem,
                "active_states": next_states,
                "used_transitions": used_edges,
                "status": status,
            }
        )
        current_states = next_states

    return steps


def generate_test_string(fsm: FSMDefinition, mode: str = "random") -> str:
    if not fsm.alphabet:
        return ""

    if mode == "random":
        length = random.randint(2, 5)
        return "".join(random.choice(fsm.alphabet) for _ in range(length))

    queue: deque[Tuple[List[str], str]] = deque([([fsm.start_state], "")])
    visited: Set[Tuple[str, ...]] = {tuple(sorted([fsm.start_state]))}

    found_accepted: str | None = None
    found_rejected: str | None = None

    while queue and (found_accepted is None or found_rejected is None):
        curr_states, curr_str = queue.popleft()
        if len(curr_str) > 8:
            continue

        is_acc = evaluate_acceptance(fsm, curr_states) == "ACCEPTED"
        if is_acc and found_accepted is None and len(curr_str) > 0:
            found_accepted = curr_str
        elif not is_acc and found_rejected is None and len(curr_str) > 0:
            found_rejected = curr_str

        for sym in fsm.alphabet:
            nxt_states: List[str] = []
            for st in curr_states:
                for tgt in fsm.transitions.get((st, sym), []):
                    if tgt not in nxt_states:
                        nxt_states.append(tgt)
            nxt_str = curr_str + sym
            sig = tuple(sorted(nxt_states))
            if nxt_states and sig not in visited and len(nxt_str) <= 8:
                visited.add(sig)
                queue.append((nxt_states, nxt_str))

    if mode == "acceptable":
        return found_accepted if found_accepted is not None else "".join(random.choice(fsm.alphabet) for _ in range(3))
    if mode == "unacceptable":
        return found_rejected if found_rejected is not None else "".join(random.choice(fsm.alphabet) for _ in range(3))

    return "".join(random.choice(fsm.alphabet) for _ in range(3))


def serialize_fsm(fsm: FSMDefinition) -> Dict[str, Any]:
    edges = [
        {"from": src, "symbol": sym, "to": tgt}
        for (src, sym), targets in fsm.transitions.items()
        for tgt in targets
    ]
    return {
        "states": fsm.states,
        "alphabet": fsm.alphabet,
        "start_state": fsm.start_state,
        "accept_states": sorted(fsm.accept_states),
        "transitions": edges,
    }