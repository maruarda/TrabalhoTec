import sys
from typing import List, Tuple, Set

BLANK = "_"     
LEFT = "l"
RIGHT = "r"
STAY = "*"

SENT_LEFT = "#"  
SENT_END  = "&"  

Transition = Tuple[str, str, str, str, str] 


def parse_program(lines: List[str]) -> Tuple[str, List[Transition]]:
    header = None
    trans: List[Transition] = []
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        if s.startswith(";"):
            if header is None:
                header = s
            continue
        parts = s.split()
        if len(parts) != 5:
            raise ValueError(f"Linha inválida (esperado 5 campos): {s}")
        q, r, w, d, qp = parts
        if d not in (LEFT, RIGHT, STAY):
            raise ValueError(f"Direção inválida '{d}' em: {s}")
        trans.append((q, r, w, d, qp))
    if header not in (";S", ";I"):
        raise ValueError("Primeira linha deve ser ;S ou ;I")
    return header, trans


def collect_symbols(trans: List[Transition]) -> Set[str]:
    syms: Set[str] = set([BLANK, SENT_LEFT, SENT_END])
    for (q, r, w, d, qp) in trans:
        syms.add(r)
        syms.add(w)
    return syms


def emit(transitions: List[Transition]) -> str:
    return "\n".join([" ".join(t) for t in transitions])


def rename_if_conflict(states_in: Set[str], new: str) -> str:
    if new not in states_in:
        return new
    i = 1
    while f"{new}_{i}" in states_in:
        i += 1
    return f"{new}_{i}"


def translate_S_to_I(trans: List[Transition]) -> Tuple[str, List[Transition]]:
    out: List[Transition] = []
    states: Set[str] = set([q for q, _, _, _, _ in trans] + [qp for *_, qp in trans])
    tape_syms = collect_symbols(trans)
    tape_syms.add(SENT_LEFT)
    tape_syms.add(SENT_END)

    s_init = rename_if_conflict(states, "_init")
    s_mark = rename_if_conflict(states, "_mark_left")
    s_go = rename_if_conflict(states, "_back_to_0")
    states.update([s_init, s_mark, s_go])

    possible_starts = sorted(collect_symbols(trans) | {BLANK, "0", "1"})

    for sym in possible_starts:
        out.append((s_init, sym, sym, LEFT, s_mark))

    out.append((s_mark, BLANK, SENT_LEFT, RIGHT, s_go))

    for sym in possible_starts:
        out.append((s_go, sym, sym, STAY, "0"))

    for (q, r, w, d, qp) in trans:
        if d != LEFT:
            out.append((q, r, w, d, qp))
        else:
            chk = rename_if_conflict(states, f"_LCHK_{q}_{r}")
            states.add(chk)
            out.append((q, r, w, LEFT, chk))
            out.append((chk, SENT_LEFT, SENT_LEFT, RIGHT, qp))
            for sym in tape_syms:
                if sym == SENT_LEFT:
                    continue
                out.append((chk, sym, sym, STAY, qp))

    orig0 = rename_if_conflict(states, "_orig0")
    renamed: List[Transition] = []
    for (q, r, w, d, qp) in out:
        rq = orig0 if q == "0" else q
        rqp = orig0 if qp == "0" else qp
        renamed.append((rq, r, w, d, rqp))
    out = renamed

    for sym in possible_starts:
        out.insert(0, ("0", sym, sym, STAY, s_init))

    header = ";I"
    return header, out


def translate_I_to_S(trans: List[Transition]) -> Tuple[str, List[Transition]]:
    out: List[Transition] = []
    states: Set[str] = set([q for q, _, _, _, _ in trans] + [qp for *_, qp in trans])
    tape_syms = sorted(collect_symbols(trans) | {"0", "1"})
    tape_syms = sorted(set(tape_syms) | {SENT_LEFT, SENT_END, BLANK})

    def lchk_state(q: str, r: str) -> str:
        return rename_if_conflict(states, f"_LCHK_{q}_{r}")

    def rchk_state(q: str, r: str) -> str:
        return rename_if_conflict(states, f"_RCHK_{q}_{r}")

    orig0 = rename_if_conflict(states, "_orig0")

    possible_starts = sorted(set(tape_syms))
    for sym in possible_starts:
        out.append(("0", sym, sym, STAY, orig0))

    for (q, r, w, d, qp) in trans:
        if q == "0":
            q = orig0
        if qp == "0":
            qp = orig0

        if d == LEFT:
            chk = lchk_state(q, r)
            states.add(chk)
            out.append((q, r, w, LEFT, chk))
            out.append((chk, SENT_LEFT, SENT_LEFT, RIGHT, qp))
            for sym in tape_syms:
                if sym == SENT_LEFT:
                    continue
                out.append((chk, sym, sym, STAY, qp))
        elif d == RIGHT:
            chk = rchk_state(q, r)
            states.add(chk)
            out.append((q, r, w, RIGHT, chk))
            out.append((chk, SENT_END, BLANK, RIGHT, rename_if_conflict(states, f"{chk}_WEND")))
            wend = rename_if_conflict(states, f"{chk}_WEND")
            states.add(wend)
            out.append((wend, BLANK, SENT_END, LEFT, qp))
            for sym in tape_syms:
                if sym == SENT_END:
                    continue
                out.append((chk, sym, sym, STAY, qp))
        else:
            out.append((q, r, w, d, qp))

    header = ";S"
    return header, out


def main():
    if len(sys.argv) != 3:
        print("Uso: python tradutor_mt.py <entrada.in> <saida.out>")
        sys.exit(1)

    inp, outp = sys.argv[1], sys.argv[2]
    with open(inp, "r", encoding="utf-8") as f:
        lines = f.readlines()

    header, trans = parse_program(lines)

    if header == ";S":
        new_header, out_trans = translate_S_to_I(trans)
    else:
        new_header, out_trans = translate_I_to_S(trans)

    with open(outp, "w", encoding="utf-8") as f:
        f.write(new_header + "\n")
        f.write(emit(out_trans) + "\n")

    print(f"Traduzido em {outp} ({';S' if header == ';I' else ';I'}).")


if __name__ == "__main__":
    main()
